using System.Windows;
using System.Windows.Controls;

namespace NexORIS.Desktop.Theme;

public static class Shape
{
    /// <summary>
    /// A radius limited to half of the shorter side. Border alone turns a radius that is too large into an ellipse.
    /// </summary>
    public static readonly DependencyProperty CornerProperty = DependencyProperty.RegisterAttached("Corner", typeof(CornerRadius), typeof(Shape),
        new PropertyMetadata(new CornerRadius(), (d, _) =>
        {
            var border = (Border)d;
            border.SizeChanged -= Resized;
            border.SizeChanged += Resized;
            Fit(border);
        }));
    public static CornerRadius GetCorner(DependencyObject d) => (CornerRadius)d.GetValue(CornerProperty);
    public static void SetCorner(DependencyObject d, CornerRadius value) => d.SetValue(CornerProperty, value);

    private static void Resized(object sender, SizeChangedEventArgs e) => Fit((Border)sender);

    private static void Fit(Border border)
    {
        var half = Math.Min(border.ActualWidth, border.ActualHeight) / 2;
        border.CornerRadius = new CornerRadius(Math.Min(GetCorner(border).TopLeft, half));
    }
}
