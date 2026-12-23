using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Interop;
using System.Windows.Media;

namespace NexORIS.Desktop.Theme;

/// <summary>
/// Rounds and colors the native frame through DWM. Windows 11 does it; older versions ignore the call and keep square corners.
/// The native frame keeps the shadow, snapping and accessibility, and avoids a transparent window, which costs rendering speed.
/// </summary>
internal static class WindowFrame
{
    private const int DarkMode = 20, CornerPreference = 33, CaptionColor = 35, TextColor = 36, SystemDefault = -1;

    public static void Apply(Window window, bool dark, bool rounded, bool colored, Color caption, Color text)
    {
        var handle = new WindowInteropHelper(window).EnsureHandle();
        Set(handle, DarkMode, dark ? 1 : 0);
        Set(handle, CornerPreference, rounded ? 2 : 1);
        Set(handle, CaptionColor, colored ? Reference(caption) : SystemDefault);
        Set(handle, TextColor, colored ? Reference(text) : SystemDefault);
    }

    private static int Reference(Color c) => c.R | c.G << 8 | c.B << 16;

    private static void Set(IntPtr window, int attribute, int value) => _ = DwmSetWindowAttribute(window, attribute, ref value, sizeof(int));

    [DllImport("dwmapi.dll")]
    private static extern int DwmSetWindowAttribute(IntPtr window, int attribute, ref int value, int size);
}
