Set fso = CreateObject("Scripting.FileSystemObject")
klasor = fso.GetParentFolderName(WScript.ScriptFullName)
Set kabuk = CreateObject("WScript.Shell")
kabuk.CurrentDirectory = klasor

venvPyw = klasor & "\venv\Scripts\pythonw.exe"
If fso.FileExists(venvPyw) Then
    pyw = venvPyw
Else
    pyw = "pythonw.exe"
End If

kabuk.Run Chr(34) & pyw & Chr(34) & " " & Chr(34) & klasor & "\main.py" & Chr(34), 0, False
