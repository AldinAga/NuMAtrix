using System.IO;
using System.Windows;
using System.Windows.Automation.Peers;
using System.Windows.Automation.Provider;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using NexORIS.Branding;
using NexORIS.Desktop.Theme;

namespace NexORIS.Desktop.Tests;

public class BehaviorTests(Ui ui)
{
    private static void Click(DependencyObject root, string text)
    {
        var button = Ui.Visible<Button>(root).Single(b => b.Content as string == text);
        ((IInvokeProvider)new ButtonAutomationPeer(button).GetPattern(PatternInterface.Invoke)).Invoke();
        Ui.Settle();
    }

    private static Color Token(string name) => ((SolidColorBrush)Application.Current.Resources[name + "Brush"]).Color;

    [Fact]
    public void Unreadable_color_is_refused_and_a_good_one_is_published() => ui.Run(() =>
    {
        var shell = ui.Shell("nexoris", page: "branding");
        var window = new MainWindow(shell);
        Ui.With(window, () =>
        {
            var before = Token("Action");
            (shell.EditAction, shell.EditReason) = ("#EEEEEE", "Trial");
            Click(window, shell["br.publish"]);
            Assert.Equal(("Danger", 1, before), (shell.Notice!.Kind, shell.Versions.Count, Token("Action")));

            shell.EditAction = "#0B5C55";
            shell.EditReason = "Trial";
            Click(window, shell["br.publish"]);
            Assert.Equal(("Success", 2, "#FF0B5C55"), (shell.Notice!.Kind, shell.Versions.Count, Token("Action").ToString()));

            shell.SelectedVersion = shell.Versions.Single(v => v.Number == 1);
            shell.Restore();
            Assert.Equal((3, before), (shell.Versions.Count, Token("Action")));
        });
    });

    [Fact]
    public void Publishing_stores_only_what_was_changed() => ui.Run(() =>
    {
        var shell = ui.Shell("nexoris", page: "branding");
        Ui.With(new MainWindow(shell), () =>
        {
            (shell.EditCompany, shell.EditReason) = ("Test d.o.o.", "Name");
            shell.Publish();
            Assert.Equal("""{"identity":{"companyName":"Test d.o.o."},"themes":{"light":{}}}""", shell.Versions[0].Changes.ToJsonString());
        });
    });

    [Fact]
    public void Someone_elses_publication_is_reported_and_not_overwritten() => ui.Run(() =>
    {
        var (ana, marko) = ui.TwoShells("nexoris", "branding");
        (ana.EditProduct, ana.EditReason) = ("Ana ERP", "First");
        ana.Publish();
        (marko.EditProduct, marko.EditReason) = ("Marko ERP", "Late");
        marko.Publish();
        Assert.Equal(("Danger", 2), (marko.Notice!.Kind, marko.Versions.Count));
        Assert.Contains("2", marko.Findings.Single().Text);
    });

    [Theory]
    [InlineData("nexoris", "numanovic")]
    [InlineData("numanovic", "nexoris")]
    public void Switching_the_brand_changes_every_token_in_the_open_window(string from, string to) => ui.Run(() =>
    {
        var shell = ui.Shell(from);
        var window = new MainWindow(shell);
        Ui.With(window, () =>
        {
            shell.ProfileId = to;
            Ui.Settle();
            foreach (var token in typeof(BrandTheme).GetProperties().Where(p => p.PropertyType == typeof(string)))
                Assert.Equal((string)token.GetValue(shell.Brand.Themes.Light)!, "#" + Token(token.Name).ToString()[3..], ignoreCase: true);
            foreach (var corner in typeof(BrandCorners).GetProperties().Where(p => p.PropertyType == typeof(int)))
                Assert.Equal((int)corner.GetValue(shell.Brand.Corners)!, ((CornerRadius)Application.Current.Resources[corner.Name + "Corner"]).TopLeft);
            Assert.Equal(shell.Brand.Corners.Card, Ui.Visible<Border>(window).Where(b => b.Style == window.FindResource("Card")).Max(b => b.CornerRadius.TopLeft));
            Assert.StartsWith(shell.ProductName, shell.PageTitle);
            Assert.NotNull(window.Icon);
        });
    });

    /// <summary>The editor shows the last usable version, so that is what an edit continues from.</summary>
    [Fact]
    public void Edit_does_not_revive_a_version_that_was_skipped() => ui.Run(() =>
    {
        var (shell, file) = ui.ShellWithHistory("nexoris", "branding");
        File.AppendAllText(file, """{"Number":2,"At":"2026-01-01T00:00:00+00:00","By":"x","Reason":"by hand","Changes":{"identity":{"productName":"Hidden ERP"},"palette":{"primary":"red"}}}""" + "\n{half");
        shell.ProfileId = "nexoris";
        Assert.Equal("NexORIS", shell.EditProduct);
        Assert.Contains(shell.Findings, f => f.Text.StartsWith(shell["br.damaged"][..15]));
        (shell.EditCompany, shell.EditReason) = ("Test d.o.o.", "Name");
        shell.Publish();
        Assert.Equal(("NexORIS", "Test d.o.o."), (shell.Brand.Identity.ProductName, shell.Brand.Identity.CompanyName));
    });

    [Fact]
    public void Busy_version_file_is_reported() => ui.Run(() =>
    {
        var (shell, file) = ui.ShellWithHistory("nexoris", "branding");
        (shell.EditCompany, shell.EditReason) = ("Test d.o.o.", "Name");
        using (new FileStream(file, FileMode.Open, FileAccess.ReadWrite, FileShare.None))
            shell.Publish();
        Assert.Equal(shell["br.busy"], shell.Findings.Single().Text);
    });

    /// <summary>The last line of defence behind the validator: whatever is in the file, the window opens.</summary>
    [Theory]
    [InlineData("<path d='M0 0L1e999 1e999'/>")]
    [InlineData("<rect width='-1' height='5'/>")]
    [InlineData("<path d='banana'/>")]
    public void Logo_that_cannot_be_drawn_is_refused_by_the_reader(string content) => ui.Run(() =>
    {
        var file = Path.Combine(Path.GetTempPath(), Guid.NewGuid() + ".svg");
        File.WriteAllText(file, $"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 10'>{content}</svg>");
        try
        {
            Assert.Null(Shell.Load(file, SvgLogo.Load));
        }
        finally
        {
            File.Delete(file);
        }
    });

    /// <summary>The validator does not decode the picture, so damaged pixels reach the reader. It may show or refuse them, but not throw or keep the file locked.</summary>
    [Fact]
    public void Picture_with_damaged_pixels_does_not_stop_the_program() => ui.Run(() =>
    {
        var png = File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "assets/branding/numanovic/NUMANOVIC-wide.png"));
        Array.Fill(png, (byte)0xFF, png.Length / 2, 2000);
        var file = Path.Combine(Path.GetTempPath(), Guid.NewGuid() + ".png");
        File.WriteAllBytes(file, png);
        try
        {
            Assert.Null(Record.Exception(() => Shell.Load(file, Shell.Picture)));
        }
        finally
        {
            File.Delete(file);
        }
    });

    [Theory]
    [InlineData("numanovic", true)]
    [InlineData("nexoris", false)]
    public void Document_has_the_logo_and_letterhead_of_the_profile(string profile, bool centered) => ui.Run(() =>
    {
        var window = new MainWindow(ui.Shell(profile, page: "document"));
        Ui.With(window, () =>
        {
            var paper = Paper(window);
            var logo = Assert.Single(Ui.Visible<Image>(paper));
            Assert.Equal(centered, logo.Source is BitmapSource);
            // Layout rounds to whole pixels.
            Assert.Equal(logo.ActualWidth * logo.Source.Height / logo.Source.Width, logo.ActualHeight, tolerance: 1);
            var place = logo.TransformToVisual(paper).TransformBounds(new Rect(logo.RenderSize));
            Assert.Equal(centered, Math.Abs(place.Left + place.Width / 2 - paper.ActualWidth / 2) < 1);
        });
    });

    [Fact]
    public void Daily_report_sections_agree() => ui.Run(() =>
    {
        var report = ui.Shell("numanovic").Report;
        Assert.Equal(266_100m, report.Total);
        Assert.Equal(report.Total, report.Sellers.Sum(g => g.Total));
        Assert.Equal(report.Total, report.Suppliers.Sum(g => g.Total));
        Assert.All(report.Suppliers, g => Assert.Equal((g.Total, g.Count), (g.Items.Sum(i => i.Value), g.Items.Sum(i => i.Quantity))));
        // Delivery is on two contracts and must be one row.
        Assert.Equal((2m, 5_600m), report.Suppliers.SelectMany(g => g.Items).Where(i => i.Code == "900001").Select(i => (i.Quantity, i.Value)).Single());
        Assert.Equal(["D-0101, D-0103", "D-0102"], report.Sellers.Select(g => g.Contracts));
        Assert.Equal(["28", "0", "30"], report.Contracts.Select(c => c.TermText));
    });

    /// <summary>The amounts are worked out by hand from the sample lines.</summary>
    [Theory]
    [InlineData("quote", "151.600,00 30.320,00 181.920,00")]
    [InlineData("contract", "103.060,00 30.000,00 73.060,00")]
    [InlineData("invoice", "151.600,00 30.320,00 181.920,00")]
    [InlineData("advance", "50.000,00 10.000,00 60.000,00")]
    [InlineData("credit", "28.900,00 5.780,00 34.680,00")]
    [InlineData("purchase", "140.000,00 28.000,00 168.000,00")]
    [InlineData("return", "12.000,00 2.400,00 14.400,00")]
    [InlineData("costing", "140.000,00 7.000,00 65.100,00 212.100,00 42.420,00 254.520,00")]
    [InlineData("transfer", "127.440,00")]
    [InlineData("pricechange", "-4.600,00")]
    [InlineData("stocktake", "-17.850,00")]
    [InlineData("service", "3.400,00")]
    [InlineData("finished", "240.000,00")]
    [InlineData("openitems", "146.720,00")]
    [InlineData("offset", "120.000,00")]
    [InlineData("assignment", "90.000,00")]
    [InlineData("cash", "8.650,00")]
    [InlineData("receipt", "13.600,00 13.600,00 0,00 13.600,00")]
    [InlineData("einvoice", "151.600,00 30.320,00 181.920,00")]
    [InlineData("travel", "10.000,00")]
    [InlineData("travelcosts", "14.646,50 10.000,00 4.646,50")]
    [InlineData("payslip", "84.407,23 5.000,00 79.407,23")]
    [InlineData("payroll", "356.528,00 54.013,99 410.541,99")]
    [InlineData("assetinuse", "1.200.000,00")]
    [InlineData("assetcard", "1.800.000,00")]
    [InlineData("depreciation", "948.000,00")]
    [InlineData("assetwriteoff", "240.000,00 216.000,00 24.000,00")]
    [InlineData("kir", "36.806,67")]
    [InlineData("kpr", "27.300,00")]
    [InlineData("kep", "2.583.110,00")]
    public void Totals_of_the_sample_documents_are_right(string id, string amounts) => ui.Run(() =>
    {
        var document = ui.Shell("numanovic").Documents.Single(d => d.Id == id);
        Assert.Equal(amounts, string.Join(' ', document.Sums.Append(document.Main!).Select(f => f.Value)));
    });

    [Fact]
    public void Posting_order_is_balanced_and_an_offset_is_the_same_on_both_sides() => ui.Run(() =>
    {
        var documents = ui.Shell("numanovic").Documents;
        string[] Sums(string id, int last) => [.. documents.Single(d => d.Id == id).Sections.OfType<TableSection>().SelectMany(t => t.Sum.TakeLast(last)).Select(c => c.Text)];
        Assert.Equal(["181.920,00", "181.920,00"], Sums("posting", 2));
        Assert.Equal(["120.000,00", "120.000,00"], Sums("offset", 1));
    });

    [Fact]
    public void Sample_receipt_says_that_it_is_not_fiscal_in_letters_twice_as_large_as_the_data() => ui.Run(() =>
    {
        var shell = ui.Shell("numanovic", page: "document");
        shell.Document = shell.Documents.Single(d => d.Id == "receipt");
        var window = new MainWindow(shell);
        Ui.With(window, () =>
        {
            var receipt = shell.Document;
            Assert.Equal("OBUKA\nOVO NIJE FISKALNI RAČUN", receipt.Mark);
            Assert.Equal("OVO NIJE FISKALNI RAČUN", receipt.Ending);
            var texts = Ui.Visible<TextBlock>(Paper(window)).ToList();
            var mark = texts.Single(t => t.Text == receipt.Mark).FontSize;
            // The heading names the kind of page; it is not data of the receipt.
            Assert.All(texts.Where(t => t.Text != receipt.Mark && t.Text != receipt.Title), t => Assert.True(mark >= 2 * t.FontSize, t.Text));
            // 40 to 50 mm at 96 dots per inch.
            var code = (Border)texts.Single(t => t.Text == receipt.Code).Parent;
            Assert.InRange(code.ActualWidth, 151.2, 189);
            Assert.Equal(code.ActualWidth, code.ActualHeight);
        });
    });

    [Theory]
    [InlineData("numanovic")]
    [InlineData("nexoris")]
    public void Every_document_fits_on_the_page_and_has_one_logo(string profile) => ui.Run(() =>
    {
        var shell = ui.Shell(profile, page: "document");
        shell.SignIn("direktor");
        Assert.Equal(shell.Documents.Count, shell.Documents.Select(d => d.Id).Distinct().Count());
        var window = new MainWindow(shell);
        Ui.With(window, () =>
        {
            foreach (var document in shell.Documents)
            {
                shell.Document = document;
                Ui.Settle();
                var paper = Paper(window);
                var content = (DockPanel)paper.Child;
                var bottom = content.Children.OfType<StackPanel>().Where(s => s.IsVisible).Max(s => s.TransformToVisual(paper).TransformBounds(new Rect(s.RenderSize)).Bottom);
                Assert.True(bottom < content.Children[0].TransformToVisual(paper).Transform(new()).Y, $"{document.Id} runs into its footer");
                Assert.Single(Ui.Visible<Image>(paper));
                Assert.Contains(Ui.Visible<TextBlock>(paper), t => t.Text == document.Title);
                Assert.Contains(Ui.Visible<TextBlock>(paper), t => t.Text == shell["doc.sample"]);
            }
        });
    });

    [Fact]
    public void Brand_switch_is_shown_only_on_request() => ui.Run(() =>
    {
        foreach (var asked in new[] { false, true })
        {
            var window = new MainWindow(ui.Shell("numanovic", brands: asked));
            Ui.With(window, () => Assert.Equal(asked, Ui.Visible<ListBox>(window).Any(l => l.Items.Contains("nexoris"))));
        }
    });

    [Fact]
    public void Company_without_a_logo_is_named_in_letters_and_never_gets_the_logo_of_the_program() => ui.Run(() =>
    {
        var (shell, _) = ui.ShellWithHistory("nexoris", "document");
        (shell.EditCompany, shell.EditReason) = ("Test d.o.o.", "Name");
        shell.Publish();
        var window = new MainWindow(shell);
        Ui.With(window, () =>
        {
            Assert.Empty(Ui.Visible<Image>(Paper(window)));
            Assert.Contains(Ui.Visible<TextBlock>(Paper(window)), t => t.Text == "Test d.o.o." && t.FontSize == 24);
        });
    });

    private static Border Paper(Window window) => Ui.Visible<Border>(window).Single(b => b.Name == "Page");

    /// <summary>Every finding must have words in every language, or the screen fails when it is needed most.</summary>
    [Theory]
    [InlineData("sr-Latn-RS")]
    [InlineData("en")]
    public void Every_refusal_has_words(string language) => ui.Run(() =>
    {
        var shell = ui.Shell("numanovic", language: language);
        foreach (var code in new[] { "schema", "missing", "contrast", "placeholder", "name", "fontFallback", "fontLicence", "assetMissing", "assetUnsafe" })
            Assert.NotEmpty(string.Format(shell["f." + code], "a", "b", "c", "d", "e"));
    });

    [Fact]
    public void Search_filters_modules_by_visible_name() => ui.Run(() =>
    {
        var shell = ui.Shell("numanovic", page: "modules");
        Ui.With(new MainWindow(shell), () =>
        {
            shell.ModuleSearch = "trea";
            Assert.Equal("treasury", Assert.Single(shell.VisibleModules).Id);
        });
    });

    [Fact]
    public void Tab_reaches_every_control_of_the_editor() => ui.Run(() =>
    {
        var window = new MainWindow(ui.Shell("numanovic", page: "branding"));
        Ui.With(window, () =>
        {
            window.Activate();
            var boxes = Ui.Visible<TextBox>(window).ToHashSet();
            var buttons = Ui.Visible<Button>(window).ToHashSet();
            window.MoveFocus(new TraversalRequest(FocusNavigationDirection.First));
            for (var i = 0; i < 60 && FocusManager.GetFocusedElement(window) is UIElement focused; i++)
            {
                boxes.Remove((focused as TextBox)!);
                buttons.Remove((focused as Button)!);
                focused.MoveFocus(new TraversalRequest(FocusNavigationDirection.Next));
            }
            Assert.Empty(boxes);
            Assert.Empty(buttons);
        });
    });

    [Fact]
    public void Dialog_has_one_button_for_Enter_and_one_for_Esc() => ui.Run(() =>
    {
        var dialog = new MessageDialog(ui.Shell("numanovic").RestoreQuestion);
        Ui.With(dialog, () =>
        {
            var buttons = Ui.Visible<Button>(dialog).ToList();
            Assert.Single(buttons, b => b.IsCancel);
            Assert.Single(buttons, b => b.IsDefault);
        });
    });

    [Fact]
    public void Nothing_animates_when_motion_is_reduced() => ui.Run(() =>
    {
        var target = new Border { Opacity = 1 };
        Motion.Animate(target, UIElement.OpacityProperty, 0, 200);
        Assert.False(target.HasAnimatedProperties);
        Assert.Equal(0, target.Opacity);

        Motion.Off = false;
        try
        {
            Motion.Animate(target, UIElement.OpacityProperty, 1, 0);
            Assert.False(target.HasAnimatedProperties);
            if (SystemParameters.ClientAreaAnimation)
            {
                Motion.Animate(target, UIElement.OpacityProperty, 0, 200);
                Assert.True(target.HasAnimatedProperties);
            }
        }
        finally
        {
            Motion.Off = true;
        }
    });

    [Fact]
    public void High_contrast_uses_the_colors_of_Windows() => ui.Run(() =>
    {
        var target = new ResourceDictionary();
        ThemeResources.Apply(target, ui.Shell("numanovic").Brand, dark: false, highContrast: true, Path.GetTempPath());
        Assert.Equal(SystemColors.WindowTextColor, ((SolidColorBrush)target["TextBrush"]).Color);
        Assert.Equal(SystemColors.WindowColor, ((SolidColorBrush)target["NavigationBrush"]).Color);
        Assert.Equal(SystemColors.HighlightColor, ((SolidColorBrush)target["SelectionEdgeBrush"]).Color);
    });

    /// <summary>The pack holds each logo as SVG and PNG, so the PNG shows whether the program draws the SVG correctly.</summary>
    [Theory]
    [InlineData("light")]
    [InlineData("dark")]
    [InlineData("icon")]
    [InlineData("stacked")]
    [InlineData("symbol")]
    [InlineData("mono-black")]
    public void Logo_is_drawn_like_the_supplied_picture(string name) => ui.Run(() =>
    {
        var folder = Path.Combine(AppContext.BaseDirectory, "assets", "branding", "numatrix");
        var expected = new FormatConvertedBitmap(BitmapFrame.Create(new Uri(Path.Combine(folder, $"Numatrix-{name}.png"))), PixelFormats.Pbgra32, null, 0);
        var (width, height) = (expected.PixelWidth, expected.PixelHeight);
        var visual = new DrawingVisual();
        using (var context = visual.RenderOpen())
            context.DrawImage(SvgLogo.Load(Path.Combine(folder, $"Numatrix-{name}.svg")), new Rect(0, 0, width, height));
        var actual = new RenderTargetBitmap(width, height, 96, 96, PixelFormats.Pbgra32);
        actual.Render(visual);

        var (a, b) = (new byte[width * height * 4], new byte[width * height * 4]);
        expected.CopyPixels(a, width * 4, 0);
        actual.CopyPixels(b, width * 4, 0);
        var different = Enumerable.Range(0, a.Length).Count(i => Math.Abs(a[i] - b[i]) > 64) / (double)a.Length;
        Assert.True(different < 0.005, $"{different:P2} of the picture differs");
    });
}
