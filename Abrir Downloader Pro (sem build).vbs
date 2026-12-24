' Abre o Downloader Pro direto do codigo (main.py), sem compilar e sem VS Code.
' Da duplo clique. Nao aparece janela preta. Alteracoes no codigo valem na proxima vez que abrir.
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
pasta = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = pasta
' 0 = janela escondida; pythonw roda o programa sem console
shell.Run "cmd /c pythonw main.py", 0, False
