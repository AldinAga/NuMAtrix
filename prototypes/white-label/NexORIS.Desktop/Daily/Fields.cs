using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

namespace NexORIS.Desktop.Daily;

internal static class Fields
{
    /// <summary>The first text field inside a generated row.</summary>
    public static TextBox? FindField(this DependencyObject root) =>
        root as TextBox ?? Enumerable.Range(0, VisualTreeHelper.GetChildrenCount(root)).Select(i => VisualTreeHelper.GetChild(root, i).FindField()).FirstOrDefault(f => f is not null);
}
