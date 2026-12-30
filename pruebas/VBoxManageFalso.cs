// VBoxManage de mentira para probar el programa instalado sin VirtualBox.
// Lee y escribe en la carpeta VBOX_FALSO: pantalla.png es la captura actual y teclas.txt, lo recibido.
using System;
using System.IO;

static class Programa {
    static int Main(string[] a) {
        string carpeta = Environment.GetEnvironmentVariable("VBOX_FALSO");
        string estado = Path.Combine(carpeta, "estado.txt");
        string uuid = "11111111-2222-3333-4444-555555555555";
        string orden = a.Length > 0 ? a[0] : "";
        if (orden == "--version") Console.WriteLine("7.2.24r170000");
        else if (orden == "list") Console.WriteLine("\"Debian de prueba\" {" + uuid + "}");
        else if (orden == "showvminfo") Console.WriteLine("name=\"Debian de prueba\"\nVMState=\"" + File.ReadAllText(estado).Trim() + "\"\naudio=\"none\"");
        else if (orden == "startvm") File.WriteAllText(estado, "running");
        else if (orden == "controlvm" && a[2] == "screenshotpng") File.Copy(Path.Combine(carpeta, "pantalla.png"), a[3], true);
        else if (orden == "controlvm" && a[2] == "keyboardputscancode") File.AppendAllText(Path.Combine(carpeta, "teclas.txt"), string.Join(" ", a, 3, a.Length - 3) + "\n");
        else if (orden == "controlvm" && a[2] == "poweroff") File.WriteAllText(estado, "poweroff");
        else { Console.Error.WriteLine("orden desconocida"); return 1; }
        return 0;
    }
}
