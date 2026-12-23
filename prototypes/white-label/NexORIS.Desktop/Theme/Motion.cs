using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Media.Animation;

namespace NexORIS.Desktop.Theme;

/// <summary>
/// The only place that animates. It moves opacity and transforms, never layout, so nothing is measured again per frame.
/// Durations are zero when the profile or Windows turns animations off.
/// </summary>
public static class Motion
{
    public static int Fast { get; set; }
    public static int Normal { get; set; }
    /// <summary>Set for pictures and tests, which must not catch a control halfway.</summary>
    public static bool Off { get; set; }
    public static bool Reduced => Off || !SystemParameters.ClientAreaAnimation;

    public static void Animate(UIElement element, DependencyProperty property, double to, int milliseconds, double? from = null)
    {
        if (Reduced || milliseconds == 0)
        {
            element.BeginAnimation(property, null);
            element.SetValue(property, to);
            return;
        }
        element.BeginAnimation(property, Ease(from, to, milliseconds));
    }

    private static DoubleAnimation Ease(double? from, double to, int milliseconds) => new()
    {
        From = from,
        To = to,
        Duration = TimeSpan.FromMilliseconds(milliseconds),
        EasingFunction = new CubicEase { EasingMode = EasingMode.EaseOut },
    };

    /// <summary>Fades and lifts an element by a few pixels each time it becomes visible.</summary>
    public static readonly DependencyProperty EnterProperty = DependencyProperty.RegisterAttached("Enter", typeof(bool), typeof(Motion),
        new PropertyMetadata(false, (d, _) => ((UIElement)d).IsVisibleChanged += Entered));
    public static bool GetEnter(DependencyObject d) => (bool)d.GetValue(EnterProperty);
    public static void SetEnter(DependencyObject d, bool value) => d.SetValue(EnterProperty, value);

    private static void Entered(object sender, DependencyPropertyChangedEventArgs e)
    {
        var element = (UIElement)sender;
        if (!(bool)e.NewValue || Reduced || Normal == 0)
            return;
        Animate(element, UIElement.OpacityProperty, 1, Normal, from: 0);
        var lift = new TranslateTransform();
        element.RenderTransform = lift;
        lift.BeginAnimation(TranslateTransform.YProperty, Ease(8, 0, Normal));
    }

    /// <summary>Opacity to fade to when <see cref="ActiveProperty"/> is true; otherwise 0.</summary>
    public static readonly DependencyProperty OpacityProperty = DependencyProperty.RegisterAttached("Opacity", typeof(double), typeof(Motion), new PropertyMetadata(1.0));
    public static double GetOpacity(DependencyObject d) => (double)d.GetValue(OpacityProperty);
    public static void SetOpacity(DependencyObject d, double value) => d.SetValue(OpacityProperty, value);

    public static readonly DependencyProperty ActiveProperty = DependencyProperty.RegisterAttached("Active", typeof(bool), typeof(Motion),
        new PropertyMetadata(false, (d, e) => Animate((UIElement)d, UIElement.OpacityProperty, (bool)e.NewValue ? GetOpacity(d) : 0, Fast)));
    public static bool GetActive(DependencyObject d) => (bool)d.GetValue(ActiveProperty);
    public static void SetActive(DependencyObject d, bool value) => d.SetValue(ActiveProperty, value);

    /// <summary>Moves a progress bar smoothly to a new value.</summary>
    public static readonly DependencyProperty ProgressProperty = DependencyProperty.RegisterAttached("Progress", typeof(double), typeof(Motion),
        new PropertyMetadata(0.0, (d, e) => Animate((ProgressBar)d, RangeBase.ValueProperty, (double)e.NewValue, Normal)));
    public static double GetProgress(DependencyObject d) => (double)d.GetValue(ProgressProperty);
    public static void SetProgress(DependencyObject d, double value) => d.SetValue(ProgressProperty, value);
}
