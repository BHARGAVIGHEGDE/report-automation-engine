DEFAULT_DATABASE_NAME = "DBName"  
DEFAULT_CONNECTION_STRING = "DRIVER={SQL Server};SERVER=localhost;DATABASE=DBName;Trusted_Connection=yes;"  


DEFAULT_CONNECTION_STRINGS = [
    "DRIVER={SQL Server};SERVER=localhost;Trusted_Connection=yes;",
    "DRIVER={SQL Server};SERVER=.;Trusted_Connection=yes;",
    "DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;Trusted_Connection=yes;",
    "DRIVER={ODBC Driver 17 for SQL Server};SERVER=.;Trusted_Connection=yes;",
    "DRIVER={ODBC Driver 13 for SQL Server};SERVER=localhost;Trusted_Connection=yes;",
    "DRIVER={ODBC Driver 13 for SQL Server};SERVER=.;Trusted_Connection=yes;",
]


DEFAULT_EMAIL_ADDRESS = "abcd.e@outlook.com;abcd@gmail.com"
DEFAULT_FILE_PATH_1 = "F:\\path" 
DEFAULT_FILE_PATH_2 = "F:\\path" 

DB_DISCOVERY_TIMEOUT = 20  
EXCLUDED_DATABASES = ['master', 'tempdb', 'model', 'msdb']


SUPPORTED_FILE_EXTENSIONS = ['.txt', '.csv', '.json', '.xml', '.log', '.sql']
MAX_FILE_SIZE = 1000 * 1024 * 1024  

EXECUTE_SQL_QUERIES = True
MAX_SQL_RESULT_ROWS = 10  
MAX_SQL_CONTENT_LENGTH = 10000


OUTPUT_FOLDER_PREFIX = "Report_"
CSV_ENCODING = 'utf-8'

AUTO_INJECT_DATE_PARAMETERS = True 


WINDOW_TITLE = "Report Processor"
WINDOW_SIZE = "800x600"
LOG_HEIGHT = 10


LOG_LEVEL = 'INFO'
LOG_FORMAT = '%(asctime)s - %(levelname)s - %(message)s'
LOG_FILE = 'report_processor.log'

SENDGRID_API_KEY = "enter_your_api_key_here"
EMAIL_FROM = "abcd.com" 
EMAIL_SUBJECT = "Custom Report Results - {timestamp}"
EMAIL_BODY = """
Hi,

PFA results generated on {date}.


Best regards,
Report Processor System
"""
