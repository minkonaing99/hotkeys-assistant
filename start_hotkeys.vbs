Set WshShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")

' Get the directory where this script is located
strPath = objFSO.GetParentFolderName(WScript.ScriptFullName)

' Change to the script directory
WshShell.CurrentDirectory = strPath

' Activate virtual environment and run the script
strCommand = "cmd /c venv\Scripts\activate.bat && python hotkeys.py"

' Run the command in background (0 = hide window)
WshShell.Run strCommand, 0, False
