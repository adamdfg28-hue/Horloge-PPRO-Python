"""Alerte : notification Windows, son répété et fenêtre de rappel."""
import base64
import subprocess
import sys
import tkinter as tk
from xml.sax.saxutils import escape

# Identifiant de PowerShell, déjà connu de Windows : la notification n'est pas ignorée
APP = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"


def toast(titre, message):
    xml = ("<toast><visual><binding template='ToastGeneric'>"
           f"<text>{escape(titre)}</text><text>{escape(message)}</text>"
           "</binding></visual></toast>").replace("'", "&#39;").replace("’", "&#8217;")
    xml = xml.replace("template=&#39;ToastGeneric&#39;", 'template="ToastGeneric"')
    script = f"""$ErrorActionPreference = 'Stop'
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom, ContentType=WindowsRuntime] | Out-Null
$x = New-Object Windows.Data.Xml.Dom.XmlDocument
$x.LoadXml('{xml}')
$n = [Windows.UI.Notifications.ToastNotification]::new($x)
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{APP}').Show($n)
"""
    code = base64.b64encode(script.encode("utf-16-le")).decode()
    return subprocess.Popen(["powershell", "-NoProfile", "-EncodedCommand", code],
                            creationflags=subprocess.CREATE_NO_WINDOW)


def notifier(racine, titre, message):
    f = tk.Toplevel(racine, bg="white", padx=30, pady=20)
    f.title(titre)
    f.attributes("-topmost", True)
    tk.Label(f, text=titre, bg="white", fg="#C2306B", font=("Segoe UI", 16, "bold")).pack()
    tk.Label(f, text=message, bg="white", font=("Segoe UI", 11)).pack(pady=10)
    etat = tk.Label(f, bg="white", fg="#777777")
    etat.pack()
    tk.Button(f, text="Arrêter", command=f.destroy, padx=20).pack()
    f.lift()
    if sys.platform != "win32":
        racine.bell()
        return
    import winsound
    winsound.PlaySound("SystemExclamation",
                       winsound.SND_ALIAS | winsound.SND_ASYNC | winsound.SND_LOOP)
    f.bind("<Destroy>", lambda e: e.widget is f and winsound.PlaySound(None, 0))

    def echec():
        if f.winfo_exists():
            etat["text"] = "Notification Windows impossible sur cet ordinateur."

    try:
        processus = toast(titre, message)
        f.after(5000, lambda: processus.poll() not in (None, 0) and echec())
    except OSError:
        echec()
