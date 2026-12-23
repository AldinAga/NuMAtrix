using System.Globalization;
using System.Windows;
using System.Windows.Data;

namespace NexORIS.Desktop;

public sealed class VisibleWhen : IValueConverter
{
    public bool Value { get; set; }

    public object Convert(object? value, Type target, object? parameter, CultureInfo culture) => value is true == Value ? Visibility.Visible : Visibility.Collapsed;

    public object ConvertBack(object? value, Type target, object? parameter, CultureInfo culture) => throw new NotSupportedException();
}
