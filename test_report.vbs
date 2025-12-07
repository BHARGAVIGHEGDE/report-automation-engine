Set objShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")

' Use the actual server path
strScriptDir = "F:\path"

' Define log file path ( this was missing earlier)
strLogFile = strScriptDir & "\test_log.txt"

' Log script start
Set objLogFile = objFSO.OpenTextFile(strLogFile, 8, True)
objLogFile.WriteLine Now() & " - VBScript started"
objLogFile.WriteLine Now() & " - Script directory: " & strScriptDir

' Path to the batch file
strBatchFile = strScriptDir & "\run_report_processor.bat"
objLogFile.WriteLine Now() & " - Looking for batch file at: " & strBatchFile

' Check if batch file exists
If objFSO.FileExists(strBatchFile) Then
    objLogFile.WriteLine Now() & " - Batch file found, executing..."
    objLogFile.Close
    
    ' Change to the script directory first
    objShell.CurrentDirectory = strScriptDir
    
    ' Run the batch file with window hidden (0 = hidden)
    intReturn = objShell.Run("cmd /c """ & strBatchFile & """", 0, True)
    
    ' Log the result
    Set objLogFile = objFSO.OpenTextFile(strLogFile, 8, True)
    objLogFile.WriteLine Now() & " - VBScript execution completed with return code: " & intReturn
    objLogFile.Close
Else
    objLogFile.WriteLine Now() & " - ERROR: Batch file not found at " & strBatchFile
    objLogFile.WriteLine Now() & " - Available files in directory:"
    
    ' List files in directory for debugging
    Set objFolder = objFSO.GetFolder(strScriptDir)
    For Each objFile In objFolder.Files
        objLogFile.WriteLine "    " & objFile.Name
    Next
    
    objLogFile.Close
End If
