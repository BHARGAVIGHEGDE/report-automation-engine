import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import sys
import threading
import csv
from datetime import datetime, timedelta
import pyodbc
import pandas as pd
import logging
import zipfile
import tempfile
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Attachment, FileContent, FileName, FileType, Disposition
from config import *

class DatabaseProcessor:
    def __init__(self, root):
        self.root = root
        self.automated_mode = (root is None)
        
        if not self.automated_mode:
            self.root.title(WINDOW_TITLE)
            self.root.geometry(WINDOW_SIZE)
            self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
       
        self.selected_paths = []
        if not self.automated_mode:
            self.selected_database = tk.StringVar(value=DEFAULT_DATABASE_NAME)
            self.connection_string = tk.StringVar(value=DEFAULT_CONNECTION_STRING)
            self.status_var = tk.StringVar(value="Ready")
            self.email_address = tk.StringVar(value=DEFAULT_EMAIL_ADDRESS)
        else:
          
            self.selected_database_value = DEFAULT_DATABASE_NAME
            self.connection_string_value = DEFAULT_CONNECTION_STRING
            self.email_address_value = DEFAULT_EMAIL_ADDRESS
        
        
        self.setup_logging()
        
        if not self.automated_mode:
            
            self.create_widgets()
            self.discover_databases()
            self.auto_add_configured_paths()
            self.root.after(2000, self.auto_start_processing)
        else:
            self.auto_add_configured_paths()
    
    def setup_logging(self):
        logging.basicConfig(
            level=getattr(logging, LOG_LEVEL),
            format=LOG_FORMAT,
            handlers=[
                logging.FileHandler(LOG_FILE),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        title_label = ttk.Label(main_frame, text="Report  Processor", font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 10))

        auto_label = ttk.Label(main_frame, text="Auto-Processing Enabled - Will start automatically in 2 seconds", 
                              font=("Arial", 10, "bold"), foreground="green")
        auto_label.grid(row=1, column=0, columnspan=3, pady=(0, 20))

        ttk.Label(main_frame, text="Select Database:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.db_combo = ttk.Combobox(main_frame, textvariable=self.selected_database, state="readonly", width=40)
        self.db_combo.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=5, padx=(10, 0))
        refresh_btn = ttk.Button(main_frame, text="Refresh", command=self.discover_databases)
        refresh_btn.grid(row=2, column=2, padx=(10, 0), pady=5)
        
        ttk.Label(main_frame, text="Email Addresses:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.email_entry = ttk.Entry(main_frame, textvariable=self.email_address, width=40)
        self.email_entry.grid(row=3, column=1, sticky=(tk.W, tk.E), pady=5, padx=(10, 0))

        email_help = ttk.Label(main_frame, text="Separate multiple emails with semicolons (;) or commas (,). Example: email1@company.com;email2@company.com", font=("Arial", 8), foreground="gray")
        email_help.grid(row=4, column=1, sticky=tk.W, pady=(0, 5), padx=(10, 0))
        
        paths_frame = ttk.LabelFrame(main_frame, text="Physical Paths (Maximum 2 paths)", padding="10")
        paths_frame.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=20)
        paths_frame.columnconfigure(0, weight=1)

        ttk.Label(paths_frame, text="Physical Path 1:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        self.file_path_var1 = tk.StringVar(value=DEFAULT_FILE_PATH_1)
        self.file_path_entry1 = ttk.Entry(paths_frame, textvariable=self.file_path_var1, width=50)
        self.file_path_entry1.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 5), padx=(0, 5))
        ttk.Button(paths_frame, text="Browse", command=lambda: self.browse_file_path(1)).grid(row=1, column=1, pady=(0, 5))
        
        ttk.Label(paths_frame, text="Physical Path 2:").grid(row=2, column=0, sticky=tk.W, pady=(10, 5))
        self.file_path_var2 = tk.StringVar(value=DEFAULT_FILE_PATH_2)
        self.file_path_entry2 = ttk.Entry(paths_frame, textvariable=self.file_path_var2, width=50)
        self.file_path_entry2.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, 5), padx=(0, 5))
        ttk.Button(paths_frame, text="Browse", command=lambda: self.browse_file_path(2)).grid(row=3, column=1, pady=(0, 5))
        
        supported_info = f"Supported file types: {', '.join(SUPPORTED_FILE_EXTENSIONS)}"
        ttk.Label(paths_frame, text=supported_info, font=("Arial", 8), foreground="gray").grid(row=4, column=0, columnspan=2, sticky=tk.W, pady=(10, 5))
        
        path_btn_frame = ttk.Frame(paths_frame)
        path_btn_frame.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        
        ttk.Button(path_btn_frame, text="Add Path 1", command=lambda: self.add_physical_path(1)).pack(side=tk.LEFT, padx=5)
        ttk.Button(path_btn_frame, text="Add Path 2", command=lambda: self.add_physical_path(2)).pack(side=tk.LEFT, padx=5)
        ttk.Button(path_btn_frame, text="Remove Selected", command=self.remove_path).pack(side=tk.LEFT, padx=5)
        ttk.Button(path_btn_frame, text="Clear All", command=self.clear_paths).pack(side=tk.LEFT, padx=5)
        
        self.paths_listbox = tk.Listbox(paths_frame, height=4)
        self.paths_listbox.grid(row=6, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        

        financial_frame = ttk.LabelFrame(main_frame, text="Financial Summary Report", padding="10")
        financial_frame.grid(row=7, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=20)
        financial_frame.columnconfigure(1, weight=1)
        
        ttk.Label(financial_frame, text="SQL File Path:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.financial_sql_path = tk.StringVar(value="SQLQuery1.sql")
        self.financial_sql_entry = ttk.Entry(financial_frame, textvariable=self.financial_sql_path, width=50)
        self.financial_sql_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=5, padx=(10, 5))
        ttk.Button(financial_frame, text="Browse", command=self.browse_financial_sql).grid(row=0, column=2, pady=5)
        
        ttk.Label(financial_frame, text="Output File Path:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.financial_output_path = tk.StringVar()
        self.financial_output_entry = ttk.Entry(financial_frame, textvariable=self.financial_output_path, width=50)
        self.financial_output_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5, padx=(10, 5))
        ttk.Button(financial_frame, text="Browse", command=self.browse_financial_output).grid(row=1, column=2, pady=5)
        

        self.financial_btn = ttk.Button(financial_frame, text="Generate Financial Summary Report", command=self.generate_financial_report)
        self.financial_btn.grid(row=2, column=0, columnspan=3, pady=10)
        
        # Help text
        help_text = "Generates a financial summary report for the previous month using the specified SQL file and exports to Excel"
        ttk.Label(financial_frame, text=help_text, font=("Arial", 8), foreground="gray").grid(row=3, column=0, columnspan=3, sticky=tk.W, pady=(5, 0))
        
        self.process_btn = ttk.Button(main_frame, text="Process Files", command=self.start_processing)
        self.process_btn.grid(row=8, column=0, columnspan=3, pady=20)

        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=9, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        self.status_label = ttk.Label(main_frame, textvariable=self.status_var, foreground="blue")
        self.status_label.grid(row=10, column=0, columnspan=3, pady=5)
        
        log_frame = ttk.LabelFrame(main_frame, text="Log Output", padding="10")
        log_frame.grid(row=11, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(11, weight=1)
        
        self.log_text = tk.Text(log_frame, height=LOG_HEIGHT, wrap=tk.WORD)
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
    
    def auto_add_configured_paths(self):
        """Automatically add configured physical paths to the processing list"""
        # Add Physical Path 1 if it exists and is valid
        path1 = DEFAULT_FILE_PATH_1.strip()
        if path1 and path1 != "C:\\Your\\First\\Physical\\Path":
            if os.path.exists(path1):
                self.selected_paths.append(path1)
                if os.path.isfile(path1):
                    self.paths_listbox.insert(tk.END, f"[FILE] {path1}")
                else:
                    self.paths_listbox.insert(tk.END, f"[DIR] {path1}")
                self.log_message(f"Auto-added Physical Path 1: {path1}")
            else:
                self.log_message(f"Physical Path 1 not found: {path1}")
        
        # Add Physical Path 2 if it exists and is valid
        path2 = DEFAULT_FILE_PATH_2.strip()
        if path2 and path2 != "C:\\Your\\Second\\Physical\\Path":
            if os.path.exists(path2):
                self.selected_paths.append(path2)
                if os.path.isfile(path2):
                    self.paths_listbox.insert(tk.END, f"[FILE] {path2}")
                else:
                    self.paths_listbox.insert(tk.END, f"[DIR] {path2}")
                self.log_message(f"Auto-added Physical Path 2: {path2}")
            else:
                self.log_message(f"Physical Path 2 not found: {path2}")
    
    def run_automated_processing(self):
        """Run processing in automated mode without GUI"""
        self.log_message("Starting automated processing...")
        
        if not self.selected_paths:
            self.log_message("No physical paths configured for automated processing")
            return
        
        if not self.selected_database_value:
            self.log_message("No database configured for automated processing")
            return
        
        # Run the processing
        self.process_files_automated()
    
    def auto_start_processing(self):
        """Automatically start processing after verifying all values are ready"""
        self.log_message("Auto-starting processing...")
        
        # Verify database is selected
        if not self.selected_database.get():
            self.log_message(" No database selected - cannot auto-start processing")
            return
        
        # Verify email addresses are configured
        email_input = self.email_address.get().strip()
        if not email_input or email_input in ["your.email@example.com", "bhargavi@healthasyst.com;your.second.email@company.com"]:
            self.log_message(" No valid email addresses configured - cannot auto-start processing")
            return
        
        # Verify physical paths are added
        if not self.selected_paths:
            self.log_message(" No physical paths added - cannot auto-start processing")
            return
        
        # All checks passed - start processing
        self.log_message("All values verified - starting automatic processing...")
        self.log_message(f"Database: {self.selected_database.get()}")
        self.log_message(f"Email: {email_input}")
        self.log_message(f"Paths: {len(self.selected_paths)} configured")
        
        # Automatically click the Process Files button
        self.start_processing()
    
    def log_message(self, message):
        self.logger.info(message)
        if not self.automated_mode:
            self.log_text.insert(tk.END, f"{datetime.now().strftime('%H:%M:%S')} - {message}\n")
            self.log_text.see(tk.END)
            self.status_var.set(message)
            self.root.update_idletasks()
        else:
            # In automated mode, just print to console and log file
            print(f"{datetime.now().strftime('%H:%M:%S')} - {message}")
    
    def discover_databases(self):
        self.log_message("Discovering available databases...")
        try:
            connection_strings = DEFAULT_CONNECTION_STRINGS
            databases = []
            working_connection = None
            for conn_str in connection_strings:
                try:
                    conn = pyodbc.connect(conn_str, timeout=DB_DISCOVERY_TIMEOUT)
                    working_connection = conn_str
                    cursor = conn.cursor()
                    excluded_dbs = "', '".join(EXCLUDED_DATABASES)
                    cursor.execute(f"SELECT name FROM sys.databases WHERE name NOT IN ('{excluded_dbs}')")
                    databases = [row[0] for row in cursor.fetchall()]
                    conn.close()
                    break
                except Exception:
                    continue
            if databases:
                self.db_combo['values'] = databases
                self.connection_string.set(working_connection)
                self.log_message(f"Found {len(databases)} databases: {', '.join(databases)}")
            else:
                self.log_message("No databases found. Please check your connection settings.")
                self.connection_string.set("DRIVER={SQL Server};SERVER=localhost;Trusted_Connection=yes;")
        except Exception as e:
            self.log_message(f"Error discovering databases: {str(e)}")
            self.connection_string.set("DRIVER={SQL Server};SERVER=localhost;Trusted_Connection=yes;")
    
    def browse_file_path(self, path_number):
        """Browse for a file and update the corresponding entry field"""
        file_path = filedialog.askopenfilename(title=f"Select File for Path {path_number}")
        if file_path:
            if path_number == 1:
                self.file_path_var1.set(file_path)
            else:
                self.file_path_var2.set(file_path)
    
    def add_physical_path(self, path_number):
        """Add a physical path to the processing list"""
        if path_number == 1:
            file_path = self.file_path_var1.get().strip()
        else:
            file_path = self.file_path_var2.get().strip()
        
        if not file_path:
            messagebox.showerror("Error", f"Please enter a path for Physical Path {path_number}")
            return
        
        # Check if path already exists in the list
        if file_path in self.selected_paths:
            messagebox.showwarning("Warning", f"Path {path_number} is already added to the processing list")
            return
        
        # Check if we already have 2 paths
        if len(self.selected_paths) >= 2:
            messagebox.showerror("Error", "Maximum 2 physical paths are allowed")
            return
        
        # Validate the path
        if not os.path.exists(file_path):
            messagebox.showerror("Error", f"Path does not exist: {file_path}")
            return
        
        # Check if it's a file or directory
        if os.path.isfile(file_path):
            # Check file size
            if os.path.getsize(file_path) > MAX_FILE_SIZE:
                messagebox.showerror("Error", f"File too large: {file_path}")
                return
            path_type = "FILE"
        elif os.path.isdir(file_path):
            path_type = "DIR"
        else:
            messagebox.showerror("Error", f"Invalid path type: {file_path}")
            return
        
        # Add to the list
        self.selected_paths.append(file_path)
        self.paths_listbox.insert(tk.END, f"[{path_type}] {file_path}")
        self.log_message(f"Added Physical Path {path_number}: {file_path}")
        
        # Clear the entry field after adding
        if path_number == 1:
            self.file_path_var1.set("")
        else:
            self.file_path_var2.set("")

    
    def remove_path(self):
        """Remove selected path from the processing list"""
        selection = self.paths_listbox.curselection()
        if selection:
            idx = selection[0]
            removed = self.selected_paths.pop(idx)
            self.paths_listbox.delete(idx)
            self.log_message(f"Removed path: {removed}")
        else:
            messagebox.showwarning("Warning", "Please select a path to remove")
    
    def clear_paths(self):
        self.selected_paths.clear()
        self.paths_listbox.delete(0, tk.END)
        self.log_message("Cleared all paths")
    
    def browse_financial_sql(self):
        """Browse for SQL file for financial summary report"""
        file_path = filedialog.askopenfilename(
            title="Select SQL File for Financial Summary Report",
            filetypes=[("SQL files", "*.sql"), ("All files", "*.*")]
        )
        if file_path:
            self.financial_sql_path.set(file_path)
    
    def browse_financial_output(self):
        """Browse for output file path for financial summary report"""
        file_path = filedialog.asksaveasfilename(
            title="Save Financial Summary Report As",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")]
        )
        if file_path:
            self.financial_output_path.set(file_path)
    
    def generate_financial_report(self):
        """Generate financial summary report from GUI"""
        if not self.selected_database.get():
            messagebox.showerror("Error", "Please select a database")
            return
        
        sql_file = self.financial_sql_path.get().strip()
        if not sql_file:
            messagebox.showerror("Error", "Please specify SQL file path")
            return
        
        if not os.path.exists(sql_file):
            messagebox.showerror("Error", f"SQL file not found: {sql_file}")
            return
        
        output_file = self.financial_output_path.get().strip()
        if not output_file:
            # Generate default output file name
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"FinancialSummaryReport_{timestamp}.xlsx"
            self.financial_output_path.set(output_file)
        
        # Disable button during processing
        self.financial_btn.config(state='disabled')
        self.progress.start()
        
        # Run in separate thread
        threading.Thread(target=self._generate_financial_report_thread, 
                        args=(sql_file, output_file), daemon=True).start()
    
    def _generate_financial_report_thread(self, sql_file, output_file):
        """Thread function for generating financial report"""
        try:
            result_file = self.generate_financial_summary_report(sql_file, output_file)
            self.log_message(f"Financial summary report generated successfully: {result_file}")
            messagebox.showinfo("Success", f"Financial summary report generated successfully:\n{result_file}")
        except Exception as e:
            error_msg = f"Error generating financial summary report: {str(e)}"
            self.log_message(error_msg)
            messagebox.showerror("Error", error_msg)
        finally:
            self.financial_btn.config(state='normal')
            self.progress.stop()
    
    
    def export_sql_results_to_csv(self, results, csv_path, timestamp):
        try:
            # Look for SQL query results
            sql_result = None
            for result in results:
                if (result.get('query_result') and 
                    isinstance(result.get('query_result'), dict) and 
                    result.get('query_status', '').startswith('Success') and
                    result.get('query_result', {}).get('rows')):
                    sql_result = result
                    break

            if sql_result and sql_result['query_result'].get('rows'):
                # Export ONLY the SQL query results - clean CSV with just columns and data
                query_data = sql_result['query_result']
                columns = query_data['columns']
                rows = query_data['rows']
                
                self.log_message(f"Exporting clean SQL query results: {len(rows)} rows with {len(columns)} columns")
                
                with open(csv_path, 'w', newline='', encoding=CSV_ENCODING) as f:
                    if columns:
                        # Write column headers only
                        f.write(','.join(f'"{col}"' for col in columns) + '\n')
                    
                    # Write data rows only
                    for row in rows:
                        f.write(','.join(f'"{cell}"' for cell in row) + '\n')
                
                self.log_message(f"Successfully exported clean CSV: {len(rows)} rows with {len(columns)} columns to {csv_path}")
            else:
                # If no SQL results, create empty CSV with message
                self.log_message("No SQL query results found - creating empty CSV")
                with open(csv_path, 'w', newline='', encoding=CSV_ENCODING) as f:
                    f.write('"No Data","No query results returned"\n')
                self.log_message(f"Created empty CSV at {csv_path}")
                
        except Exception as e:
            self.log_message(f"Error exporting CSV: {str(e)}")
            # Create error CSV
            try:
                with open(csv_path, 'w', newline='', encoding=CSV_ENCODING) as f:
                    f.write(f'"Error","{str(e)}"\n')
            except:
                pass

    def send_email_with_attachment(self, output_dir, timestamp, database_name, file_count):
        """Send email with CSV files as attachment using SendGrid"""
        import ssl
        import urllib3
        import base64
        import certifi
        
        try:
            if self.automated_mode:
                email_input = self.email_address_value.strip()
            else:
                email_input = self.email_address.get().strip()
            if not email_input:
                self.log_message("No email address provided, skipping email send")
                return
            
            if SENDGRID_API_KEY == "YOUR_SENDGRID_API_KEY_HERE":
                self.log_message("SendGrid API key not configured, skipping email send")
                return

            # Parse multiple email addresses
            email_addresses = []
            for separator in [';', ',']:
                if separator in email_input:
                    email_addresses = [email.strip() for email in email_input.split(separator) if email.strip()]
                    break
            if not email_addresses:
                email_addresses = [email_input.strip()]
            
            # Remove empty strings and duplicates
            email_addresses = list(set([email for email in email_addresses if email]))
            
            if not email_addresses:
                self.log_message("No valid email addresses found, skipping email send")
                return
            
            import re
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            valid_emails = []
            for email in email_addresses:
                if re.match(email_pattern, email):
                    valid_emails.append(email)
                else:
                    self.log_message(f"Invalid email address format: {email}")
            
            if not valid_emails:
                self.log_message("No valid email addresses found, skipping email send")
                return
            
            self.log_message(f"Sending email to {len(valid_emails)} recipient(s): {', '.join(valid_emails)}")
            
            zip_filename = f"SQL_Reports_{timestamp}.zip"
            zip_path = os.path.join(tempfile.gettempdir(), zip_filename)
            
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, dirs, files in os.walk(output_dir):
                    for file in files:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, output_dir)
                        zipf.write(file_path, arcname)
            
            with open(zip_path, 'rb') as f:
                zip_content = f.read()
            
            # Prepare email content
            subject = EMAIL_SUBJECT.format(timestamp=timestamp)
            body = EMAIL_BODY.format(
                timestamp=timestamp,
                date=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                database=database_name,
                file_count=file_count
            )
            
            # Create SendGrid message
            message = Mail(
                from_email=EMAIL_FROM,
                to_emails=valid_emails,
                subject=subject,
                plain_text_content=body
            )
            
            # Add attachment
            encoded_zip = base64.b64encode(zip_content).decode()
            attachment = Attachment(
                FileContent(encoded_zip),
                FileName(zip_filename),
                FileType('application/zip'),
                Disposition('attachment')
            )
            message.attachment = attachment
            
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            os.environ['PYTHONHTTPSVERIFY'] = '0'
            os.environ['CURL_CA_BUNDLE'] = ''
            os.environ['REQUESTS_CA_BUNDLE'] = ''
            os.environ['SSL_VERIFY'] = 'false'
            os.environ['PYTHONHTTPSVERIFY'] = '0'
            
            ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            ssl_context.set_ciphers('DEFAULT@SECLEVEL=0')
            
            import requests
            from requests.adapters import HTTPAdapter
            from urllib3.util.ssl_ import create_urllib3_context
            
            original_create_urllib3_context = create_urllib3_context
            original_requests_verify = requests.Session.request
            
            def patched_create_urllib3_context(*args, **kwargs):
                context = ssl_context
                return context
            
            def patched_request(self, method, url, **kwargs):
                kwargs['verify'] = False
                return original_requests_verify(self, method, url, **kwargs)
            
            urllib3.util.ssl_.create_urllib3_context = patched_create_urllib3_context
            requests.Session.request = patched_request
            
            try:
                # Create SendGrid client
                sg = SendGridAPIClient(api_key=SENDGRID_API_KEY)
                
                # Try to send email
                response = sg.send(message)
                
            finally:
                # Restore original functions
                urllib3.util.ssl_.create_urllib3_context = original_create_urllib3_context
                requests.Session.request = original_requests_verify
            
            if response.status_code == 202:
                self.log_message(f"Email sent successfully to {len(valid_emails)} recipient(s): {', '.join(valid_emails)}")
            else:
                self.log_message(f"Email send failed with status code: {response.status_code}")
            
            # Clean up zip file
            os.remove(zip_path)
            
        except Exception as e:
            self.log_message(f"Error sending email: {str(e)}")
    
    def start_processing(self):
        if not self.selected_database.get():
            messagebox.showerror("Error", "Please select a database")
            return
        if not self.selected_paths:
            messagebox.showerror("Error", "Please add at least one physical path")
            return
        self.process_btn.config(state='disabled')
        self.progress.start()
        threading.Thread(target=self.process_files, daemon=True).start()
    
    def process_files(self):
        try:
            now = datetime.now()
            timestamp = now.strftime("%Y%m%d_%H%M%S")
            date_folder = now.strftime("%Y-%m-%d")
            output_dir = f"{OUTPUT_FOLDER_PREFIX}{date_folder}_{now.strftime('%H%M%S')}"
            os.makedirs(output_dir, exist_ok=True)
            self.log_message(f"Created output directory: {output_dir}")

            # Use simple connection string like test.py
            conn_str = f"DRIVER={{SQL Server}};SERVER=localhost;DATABASE={self.selected_database.get()};Trusted_Connection=yes;"
            self.log_message(f"Connecting to database: {self.selected_database.get()}")
            self.log_message(f"Connection string: {conn_str}")
            conn = pyodbc.connect(conn_str)

            for i, path in enumerate(self.selected_paths, 1):
                self.log_message(f"Processing path {i}/{len(self.selected_paths)}: {path}")

                files = []
                if os.path.isfile(path):
                    files = [path]
                else:
                    for root_dir, dirs, filenames in os.walk(path):
                        for filename in filenames:
                            file_path = os.path.join(root_dir, filename)
                            ext = os.path.splitext(filename)[1].lower()
                            try:
                                if ext in SUPPORTED_FILE_EXTENSIONS and os.path.getsize(file_path) <= MAX_FILE_SIZE:
                                    files.append(file_path)
                            except OSError:
                                continue
                    self.log_message(f"Found {len(files)} files in directory: {path}")

                results = []
                for file_path in files:
                    try:
                        file_size = os.path.getsize(file_path)
                        file_modified = datetime.fromtimestamp(os.path.getmtime(file_path))
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            sql_content = f.read(MAX_SQL_CONTENT_LENGTH)

                        query_status = "Skipped"
                        query_result = []
                        error_message = ""

                        if EXECUTE_SQL_QUERIES and file_path.endswith(".sql"):
                            try:
                                # Use simple pandas approach like test.py
                                self.log_message("Executing SQL query using pandas...")
                                
                                # Apply date replacement if needed
                                if AUTO_INJECT_DATE_PARAMETERS:
                                    # Calculate previous month start and end dates (same as test.py)
                                    today = datetime.now()
                                    first_day_prev_month = datetime(today.year if today.month > 1 else today.year - 1,
                                                                    today.month - 1 if today.month > 1 else 12, 1)
                                    last_day_prev_month = datetime(today.year, today.month, 1) - timedelta(days=1)
                                    
                                    # Replace date parameters with calculated previous month dates
                                    import re
                                    # Replace any @StartDate value with calculated previous month start
                                    sql_content = re.sub(
                                        r"set\s+@StartDate\s*=\s*'[^']*'",
                                        f"set @StartDate = '{first_day_prev_month.strftime('%Y-%m-%d')}'",
                                        sql_content,
                                        flags=re.IGNORECASE
                                    )
                                    # Replace any @EndDate value with calculated previous month end
                                    sql_content = re.sub(
                                        r"set\s+@EndDate\s*=\s*'[^']*'",
                                        f"set @EndDate = '{last_day_prev_month.strftime('%Y-%m-%d')}'",
                                        sql_content,
                                        flags=re.IGNORECASE
                                    )
                                    
                                    self.log_message(f"Date range: {first_day_prev_month.strftime('%Y-%m-%d')} to {last_day_prev_month.strftime('%Y-%m-%d')}")
                                
                                # Use pandas read_sql (same as test.py)
                                df = pd.read_sql(sql_content, conn)
                                
                                if len(df) > 0:
                                    query_status = f"Success - {len(df)} rows"
                                    # Convert DataFrame to the expected format
                                    query_result = {
                                        'columns': list(df.columns),
                                        'rows': df.values.tolist()
                                    }
                                    self.log_message(f"Captured {len(df)} rows with columns: {list(df.columns)}")
                                else:
                                    query_status = "Success - No data returned"
                                    query_result = {'columns': [], 'rows': []}
                                    self.log_message("No data returned from query")

                            except Exception as e:
                                query_status = "Failed"
                                error_message = str(e)
                                query_result = {'columns': [], 'rows': []}
                                self.log_message(f"SQL execution failed: {str(e)}")

                        results.append({
                            'file_path': file_path,
                            'file_name': os.path.basename(file_path),
                            'file_size': file_size,
                            'modified_date': file_modified.strftime("%Y-%m-%d %H:%M:%S"),
                            'processed_date': timestamp,
                            'file_type': os.path.splitext(file_path)[1].lower(),
                            'sql_content': sql_content[:MAX_SQL_CONTENT_LENGTH],
                            'query_result': query_result,
                            'query_status': query_status,
                            'error_message': error_message
                        })
                    except Exception as e:
                        self.log_message(f"Error processing {file_path}: {str(e)}")

                # Export results to CSV
                csv_path = os.path.join(output_dir, f"Report_{i}_{timestamp}.csv")
                self.export_sql_results_to_csv(results, csv_path, timestamp)

            conn.close()
            self.log_message("Processing complete!")

            # Send email if email address is provided
            total_files_processed = len(self.selected_paths)
            self.send_email_with_attachment(output_dir, timestamp, self.selected_database.get(), total_files_processed)

            # Auto-close the application after 3 seconds
            self.root.after(3000, self.close_application)

        except Exception as e:
            self.log_message(f"Error: {str(e)}")
            messagebox.showerror("Error", f"Processing failed: {str(e)}")
        finally:
            self.process_btn.config(state='normal')
            self.progress.stop()
    
    def on_closing(self):
        """Handle window close event (when X button is clicked)"""
        self.log_message("Application closed by user or automatically")
        self.root.quit()
        self.root.destroy()
    
    def close_application(self):
        """Close the application automatically by simulating close button click"""
        self.log_message("Closing application...")
        self.root.destroy()

    
    def generate_financial_summary_report(self, sql_file_path="SQLQuery1.sql", output_file_path=None):
        """Generate financial summary report using the provided SQL file and export to Excel"""
        try:
            self.log_message("Starting Financial Summary Report generation...")
            
            # Calculate previous month start and end dates (EXACT same as working test.py)
            today = datetime.now()
            first_day_prev_month = datetime(today.year if today.month > 1 else today.year - 1,
                                            today.month - 1 if today.month > 1 else 12, 1)
            last_day_prev_month = datetime(today.year, today.month, 1) - timedelta(days=1)
            
            self.log_message(f"Report period: {first_day_prev_month.date()} → {last_day_prev_month.date()}")
            
            # Connect to SQL Server using simple connection string like test.py
            conn_str = f"DRIVER={{SQL Server}};SERVER=localhost;DATABASE=DermDemo;Trusted_Connection=yes;"
            self.log_message(f"Connecting to database: DermDemo")
            self.log_message(f"Connection string: {conn_str}")
            conn = pyodbc.connect(conn_str)
            
            # Read SQL file
            if not os.path.exists(sql_file_path):
                raise FileNotFoundError(f"SQL file not found: {sql_file_path}")
            
            with open(sql_file_path, "r") as f:
                sql_text = f.read()
            
            # Replace the SET statements with calculated dates (dynamic replacement)
            import re
            # Replace any @StartDate value with calculated previous month start
            sql_text = re.sub(
                r"set\s+@StartDate\s*=\s*'[^']*'",
                f"set @StartDate = '{first_day_prev_month.strftime('%Y-%m-%d')}'",
                sql_text,
                flags=re.IGNORECASE
            )
            # Replace any @EndDate value with calculated previous month end
            sql_text = re.sub(
                r"set\s+@EndDate\s*=\s*'[^']*'",
                f"set @EndDate = '{last_day_prev_month.strftime('%Y-%m-%d')}'",
                sql_text,
                flags=re.IGNORECASE
            )
            
            self.log_message("Executing SQL query with updated date parameters...")
            self.log_message(f"Date range: {first_day_prev_month.strftime('%Y-%m-%d')} to {last_day_prev_month.strftime('%Y-%m-%d')}")
            
            # Log a snippet of the modified SQL for debugging
            sql_lines = sql_text.split('\n')
            for i, line in enumerate(sql_lines):
                if 'set @StartDate' in line.lower() or 'set @EndDate' in line.lower():
                    self.log_message(f"SQL Line {i+1}: {line.strip()}")
            
            # Use pandas read_sql
            self.log_message("Executing SQL query...")
            df = pd.read_sql(sql_text, conn)
            
            # Debug information
            self.log_message(f"Query returned {len(df)} rows")
            if len(df) > 0:
                self.log_message(f"Columns: {list(df.columns)}")
                self.log_message(f"First few rows: {df.head().to_string()}")
            else:
                self.log_message("No data returned from query!")
                self.log_message("This could mean:")
                self.log_message("  1. No appointments exist for the date range")
                self.log_message("  2. All appointments are filtered out by the query conditions")
                self.log_message("  3. Database connection or query execution issue")
            
            # Generate output file path if not provided
            if output_file_path is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file_path = f"FinancialSummaryReport_{timestamp}.xlsx"
            
            # Export to Excel
            df.to_excel(output_file_path, index=False)
            
            self.log_message(f"Successfully exported {len(df)} rows to {output_file_path}")
            self.log_message(f"Report period: {first_day_prev_month.date()} → {last_day_prev_month.date()}")
            
            conn.close()
            return output_file_path
            
        except Exception as e:
            self.log_message(f"Error generating financial summary report: {str(e)}")
            raise e

    def process_files_automated(self):
        """Process files in automated mode (no GUI)"""
        try:
            now = datetime.now()
            timestamp = now.strftime("%Y%m%d_%H%M%S")
            date_folder = now.strftime("%Y-%m-%d")
            output_dir = f"{OUTPUT_FOLDER_PREFIX}{date_folder}_{now.strftime('%H%M%S')}"
            os.makedirs(output_dir, exist_ok=True)
            self.log_message(f"Created output directory: {output_dir}")
            
            # Use simple connection string like test.py
            conn_str = f"DRIVER={{SQL Server}};SERVER=localhost;DATABASE={self.selected_database_value};Trusted_Connection=yes;"
            self.log_message(f"Connecting to database: {self.selected_database_value}")
            self.log_message(f"Connection string: {conn_str}")
            conn = pyodbc.connect(conn_str)
            
            for i, path in enumerate(self.selected_paths, 1):
                self.log_message(f"Processing path {i}/{len(self.selected_paths)}: {path}")
                
                files = []
                if os.path.isfile(path):
                    files = [path]
                else:
                    for root_dir, dirs, filenames in os.walk(path):
                        for filename in filenames:
                            file_path = os.path.join(root_dir, filename)
                            ext = os.path.splitext(filename)[1].lower()
                            try:
                                if ext in SUPPORTED_FILE_EXTENSIONS and os.path.getsize(file_path) <= MAX_FILE_SIZE:
                                    files.append(file_path)
                            except OSError:
                                continue
                    self.log_message(f"Found {len(files)} files in directory: {path}")
                
                results = []
                for file_path in files:
                    try:
                        file_size = os.path.getsize(file_path)
                        file_modified = datetime.fromtimestamp(os.path.getmtime(file_path))
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            sql_content = f.read(MAX_SQL_CONTENT_LENGTH)
                        query_status = "Skipped"
                        query_result = ""
                        error_message = ""
                        if EXECUTE_SQL_QUERIES and file_path.endswith(".sql"):
                             try:
                                 # Use simple pandas approach like test.py
                                 self.log_message("Executing SQL query using pandas...")
                                 
                                 # Apply date replacement if needed
                                 if AUTO_INJECT_DATE_PARAMETERS:
                                     # Calculate previous month start and end dates (same as test.py)
                                     today = datetime.now()
                                     first_day_prev_month = datetime(today.year if today.month > 1 else today.year - 1,
                                                                     today.month - 1 if today.month > 1 else 12, 1)
                                     last_day_prev_month = datetime(today.year, today.month, 1) - timedelta(days=1)
                                     
                                     # Replace date parameters with calculated previous month dates
                                     import re
                                     # Replace any @StartDate value with calculated previous month start
                                     sql_content = re.sub(
                                         r"set\s+@StartDate\s*=\s*'[^']*'",
                                         f"set @StartDate = '{first_day_prev_month.strftime('%Y-%m-%d')}'",
                                         sql_content,
                                         flags=re.IGNORECASE
                                     )
                                     # Replace any @EndDate value with calculated previous month end
                                     sql_content = re.sub(
                                         r"set\s+@EndDate\s*=\s*'[^']*'",
                                         f"set @EndDate = '{last_day_prev_month.strftime('%Y-%m-%d')}'",
                                         sql_content,
                                         flags=re.IGNORECASE
                                     )
                                     
                                     self.log_message(f"Date range: {first_day_prev_month.strftime('%Y-%m-%d')} to {last_day_prev_month.strftime('%Y-%m-%d')}")
                                 
                                 # Use pandas read_sql (same as test.py)
                                 df = pd.read_sql(sql_content, conn)
                                 
                                 if len(df) > 0:
                                     query_status = f"Success - {len(df)} rows"
                                     # Store as structured data with columns and rows
                                     query_result = {
                                         'columns': list(df.columns),
                                         'rows': df.values.tolist()
                                     }
                                     self.log_message(f"Captured {len(df)} rows with columns: {list(df.columns)}")
                                 else:
                                     query_status = "Success - No data returned"
                                     query_result = {'columns': [], 'rows': []}
                                     self.log_message("No data returned from query")
                                     
                             except Exception as e:
                                 query_status = "Failed"
                                 error_message = str(e)
                                 query_result = {'columns': [], 'rows': []}
                                 self.log_message(f"SQL execution failed: {str(e)}")
                        results.append({
                            'file_path': file_path,
                            'file_name': os.path.basename(file_path),
                            'file_size': file_size,
                            'modified_date': file_modified.strftime("%Y-%m-%d %H:%M:%S"),
                            'processed_date': timestamp,
                            'file_type': os.path.splitext(file_path)[1].lower(),
                            'sql_content': sql_content[:MAX_SQL_CONTENT_LENGTH],
                            'query_result': query_result,
                            'query_status': query_status,
                            'error_message': error_message
                        })
                    except Exception as e:
                        self.log_message(f"Error processing {file_path}: {str(e)}")
                
                # Export results to CSV
                csv_path = os.path.join(output_dir, f"Report_{i}_{timestamp}.csv")
                self.export_sql_results_to_csv(results, csv_path, timestamp)
            
            conn.close()
            self.log_message("Processing complete!")
            
            # Send email if email address is provided
            total_files_processed = len(self.selected_paths)
            self.send_email_with_attachment(output_dir, timestamp, self.selected_database_value, total_files_processed)
            
            self.log_message("Automated processing completed successfully!")
        except Exception as e:
            self.log_message(f"Error in automated processing: {str(e)}")
            raise e  # Re-raise the exception so the batch file can detect the error

if __name__ == "__main__":
    import sys
    
    # Check if running in automated mode (from Task Scheduler)
    if len(sys.argv) > 1 and sys.argv[1] == "--automated":
        # Run in automated mode without GUI
        app = DatabaseProcessor(None)
        app.run_automated_processing()
    else:
        # Run in GUI mode
        root=tk.Tk()
        app = DatabaseProcessor(root)
        root.mainloop()
