using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Linq;
using Windows.Data.Json;
using Windows.Gaming.Input;
using Windows.Media.Core;
using Windows.Media.Playback;
using Windows.Storage;
using Windows.UI.Core;
using Windows.UI.Xaml;
using Windows.UI.Xaml.Controls;
using Windows.UI.Xaml.Input;
using Windows.UI.Xaml.Media;

namespace AhoyXbox
{
    public enum AppSection
    {
        Channels,
        OnDemand,
        Music,
        Radio,
        PowerHour,
        Library,
        Karaoke,
        OddAir
    }

    public static class SavedStore
    {
        private const string Key = "Ahoy_Saved_Ids";
        private const string TokenKey = "Ahoy_Id_Token";
        private const string HandleKey = "Ahoy_Id_Handle";
        private static readonly HashSet<string> savedIds = new HashSet<string>();
        private static readonly List<string> savedOrder = new List<string>();

        static SavedStore()
        {
            try
            {
                var settings = Windows.Storage.ApplicationData.Current.LocalSettings;
                if (settings.Values.TryGetValue(Key, out var val) && val is string csv && !string.IsNullOrEmpty(csv))
                {
                    foreach (var raw in csv.Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries))
                    {
                        var id = raw.Trim();
                        if (!string.IsNullOrEmpty(id) && savedIds.Add(id))
                            savedOrder.Add(id);
                    }
                }
            }
            catch { }
        }

        public static int Count => savedOrder.Count;

        public static IReadOnlyList<string> OrderedIds => savedOrder;

        public static string AccessToken
        {
            get
            {
                try
                {
                    var settings = Windows.Storage.ApplicationData.Current.LocalSettings;
                    return settings.Values.TryGetValue(TokenKey, out var val) && val is string s ? s : null;
                }
                catch { return null; }
            }
            set
            {
                try
                {
                    var settings = Windows.Storage.ApplicationData.Current.LocalSettings;
                    settings.Values[TokenKey] = value;
                }
                catch { }
            }
        }

        public static string AccountHandle
        {
            get
            {
                try
                {
                    var settings = Windows.Storage.ApplicationData.Current.LocalSettings;
                    return settings.Values.TryGetValue(HandleKey, out var val) && val is string s ? s : null;
                }
                catch { return null; }
            }
            set
            {
                try
                {
                    var settings = Windows.Storage.ApplicationData.Current.LocalSettings;
                    settings.Values[HandleKey] = value;
                }
                catch { }
            }
        }

        public static bool IsPaired => !string.IsNullOrEmpty(AccessToken);

        public static bool Contains(string id) => !string.IsNullOrEmpty(id) && savedIds.Contains(id);

        public static bool Toggle(string id)
        {
            if (string.IsNullOrEmpty(id)) return false;
            bool added;
            if (savedIds.Contains(id))
            {
                savedIds.Remove(id);
                savedOrder.Remove(id);
                added = false;
            }
            else
            {
                savedIds.Add(id);
                savedOrder.Remove(id);
                savedOrder.Insert(0, id);
                added = true;
            }
            PersistLocal();

            // Sync with AHOY ID if paired
            if (IsPaired)
            {
                _ = SyncToggleAsync(id);
            }

            return added;
        }

        private static void PersistLocal()
        {
            try
            {
                var settings = Windows.Storage.ApplicationData.Current.LocalSettings;
                settings.Values[Key] = string.Join(",", savedOrder);
            }
            catch { }
        }

        public static async System.Threading.Tasks.Task SyncLibraryAsync(bool pushLocalUnsynced = false)
        {
            var token = AccessToken;
            if (string.IsNullOrEmpty(token)) return;
            try
            {
                using (var client = new Windows.Web.Http.HttpClient())
                {
                    client.DefaultRequestHeaders.Authorization = new Windows.Web.Http.Headers.HttpCredentialsHeaderValue("Bearer", token);
                    var resp = await client.GetAsync(new Uri("https://id.ahoy.ooo/api/v1/me/library"));
                    if (resp.IsSuccessStatusCode)
                    {
                        var text = await resp.Content.ReadAsStringAsync();
                        var root = JsonObject.Parse(text);
                        if (root.ContainsKey("items"))
                        {
                            var remoteOrder = new List<string>();
                            var remoteSet = new HashSet<string>();
                            var items = root.GetNamedArray("items");
                            foreach (var item in items)
                            {
                                string parsedId = null;
                                if (item.ValueType == JsonValueType.String)
                                    parsedId = item.GetString();
                                else if (item.ValueType == JsonValueType.Object)
                                {
                                    var obj = item.GetObject();
                                    if (obj.ContainsKey("id")) parsedId = obj.GetNamedString("id");
                                    else if (obj.ContainsKey("itemId")) parsedId = obj.GetNamedString("itemId");
                                }
                                if (!string.IsNullOrWhiteSpace(parsedId) && remoteSet.Add(parsedId))
                                    remoteOrder.Add(parsedId);
                            }

                            if (pushLocalUnsynced)
                            {
                                var localOnly = savedOrder.Where(id => !remoteSet.Contains(id)).ToList();
                                foreach (var localId in localOnly)
                                {
                                    remoteSet.Add(localId);
                                    remoteOrder.Add(localId);
                                    _ = SyncToggleAsync(localId);
                                }
                            }

                            savedIds.Clear();
                            savedOrder.Clear();
                            foreach (var id in remoteOrder)
                            {
                                savedIds.Add(id);
                                savedOrder.Add(id);
                            }
                            PersistLocal();
                        }
                    }
                }
            }
            catch { }
        }

        private static async System.Threading.Tasks.Task SyncToggleAsync(string itemId)
        {
            var token = AccessToken;
            if (string.IsNullOrEmpty(token)) return;
            try
            {
                using (var client = new Windows.Web.Http.HttpClient())
                {
                    client.DefaultRequestHeaders.Authorization = new Windows.Web.Http.Headers.HttpCredentialsHeaderValue("Bearer", token);
                    var payload = new JsonObject();
                    payload.SetNamedValue("itemId", JsonValue.CreateStringValue(itemId));
                    var content = new Windows.Web.Http.HttpStringContent(payload.Stringify(), Windows.Storage.Streams.UnicodeEncoding.Utf8, "application/json");
                    await client.PostAsync(new Uri("https://id.ahoy.ooo/api/v1/me/library/toggle"), content);
                }
            }
            catch { }
        }
    }

    public sealed class Video : INotifyPropertyChanged
    {
        public event PropertyChangedEventHandler PropertyChanged;
        public string Id { get; set; }
        public string Title { get; set; }
        public string Host { get; set; }
        public string Description { get; set; }
        public string Duration { get; set; }
        public int PowerRound { get; set; }
        public double ClipStartSeconds { get; set; }
        public string DurationLabel => PowerRound > 0 ? $"#{PowerRound:D2} · 1:00" : (!string.IsNullOrEmpty(Duration) ? Duration : "LIVE");
        public string Url { get; set; }
        public string Thumbnail { get; set; }
        public string Category { get; set; }
        public List<string> Tags { get; set; }
        public bool IsSaved => SavedStore.Contains(Id);
        public Visibility SavedBadgeVisibility => SavedStore.Contains(Id) ? Visibility.Visible : Visibility.Collapsed;

        public void NotifySavedChanged()
        {
            PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(nameof(IsSaved)));
            PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(nameof(SavedBadgeVisibility)));
        }
    }

    public sealed class Channel
    {
        public string Number { get; set; }
        public string Name { get; set; }
        public string Tagline { get; set; }
        public List<Video> Videos { get; set; }
        public Windows.UI.Xaml.Media.ImageSource Artwork { get; set; }
        public string CountLabel => Videos.Count + " in rotation";
        public double EpgProgress => 65.0;
        public string NextPlayingTitle => Videos != null && Videos.Count > 1 ? ("NEXT: " + Videos[1].Title) : "NEXT: Auto-queue rotation";
    }

    public sealed partial class MainPage : Page
    {
        private readonly MediaPlayer media = new MediaPlayer();
        private readonly MediaPlayer mediaB = new MediaPlayer();
        private bool isPlayerBActive = false;
        private readonly DispatcherTimer guideTimer = new DispatcherTimer();
        private readonly DispatcherTimer oledTimer = new DispatcherTimer();
        private DateTime lastBackPressTime = DateTime.MinValue;
        private readonly DispatcherTimer pairingPollTimer = new DispatcherTimer();
        private string currentDeviceCode = null;

        private double radioEpochMs = 1767225600000;
        private bool hasRadioManifest;
        private string radioStationName = "Ahoy Radio";
        private double pendingSeekSeconds;

        private AppSection currentSection = AppSection.Channels;
        private readonly List<Channel> allChannels = new List<Channel>();
        private readonly List<Video> onDemandVideos = new List<Video>();
        private readonly List<Video> musicTracks = new List<Video>();
        private readonly List<Video> radioTracks = new List<Video>();
        private readonly List<Video> powerHourClips = new List<Video>();

        private readonly DispatcherTimer bumperTimer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(16) };
        private GamepadButtons previousBumpers;
        private bool windowActive = true;

        private const int PowerHourTotalClips = 60;
        private const int PowerHourChunkSeconds = 60;
        private readonly DispatcherTimer powerHourTimer = new DispatcherTimer();
        private readonly DispatcherTimer powerShuffleAnimTimer = new DispatcherTimer();
        private readonly Random powerRng = new Random();
        private int powerHourIndex = 0;
        private int powerHourRemainingSeconds = 60;
        private int shuffleAnimTick = 0;
        private int pendingNextPowerIndex = 0;
        private bool isPowerShuffleAnimating = false;
        private bool isPowerFinaleOpen = false;
        private bool restoreFullWindowAfterShuffle = false;

        private Channel playingChannel;
        private Channel lastWatchedChannel = null;
        private int playingIndex;
        private Video currentPlayingVideo;
        private Video focusedShelfVideo;
        private readonly List<Video> libraryVideos = new List<Video>();

        private readonly SolidColorBrush accentBrush = new SolidColorBrush(Windows.UI.Color.FromArgb(255, 255, 0, 96));
        private readonly SolidColorBrush goldBrush = new SolidColorBrush(Windows.UI.Color.FromArgb(255, 255, 185, 0));
        private readonly SolidColorBrush savedBrush = new SolidColorBrush(Windows.UI.Color.FromArgb(255, 16, 124, 16));
        private readonly SolidColorBrush savedBorderBrush = new SolidColorBrush(Windows.UI.Color.FromArgb(255, 52, 199, 89));
        private readonly SolidColorBrush inactiveBrush = new SolidColorBrush(Windows.UI.Color.FromArgb(255, 20, 21, 26));
        private readonly SolidColorBrush tabBorderBrush = new SolidColorBrush(Windows.UI.Color.FromArgb(255, 36, 38, 46));
        private readonly SolidColorBrush whiteBrush = new SolidColorBrush(Windows.UI.Color.FromArgb(255, 255, 255, 255));
        private readonly SolidColorBrush grayBrush = new SolidColorBrush(Windows.UI.Color.FromArgb(255, 160, 160, 168));

        public MainPage()
        {
            InitializeComponent();
            try
            {
                ElementSoundPlayer.State = ElementSoundPlayerState.On;
                ElementSoundPlayer.SpatialAudioMode = ElementSpatialAudioMode.On;
            }
            catch { }
            try
            {
                // Draw edge-to-edge across TV display (disables OS overscan black letterboxing)
                Windows.UI.ViewManagement.ApplicationView.GetForCurrentView().SetDesiredBoundsMode(Windows.UI.ViewManagement.ApplicationViewBoundsMode.UseCoreWindow);
            }
            catch { }

            Player.SetMediaPlayer(media);
            media.MediaOpened += MediaOpened;
            try
            {
                PlayerB.SetMediaPlayer(mediaB);
                mediaB.MediaOpened += MediaBOpened;
                mediaB.MediaEnded += Ended;
                mediaB.MediaFailed += Failed;
            }
            catch { }
            media.MediaEnded += Ended;
            media.MediaFailed += Failed;
            Loaded += LoadCatalog;
            Unloaded += Cleanup;

            // Handle Xbox OS back navigation (B button / system back)
            SystemNavigationManager.GetForCurrentView().BackRequested += Back;

            UpdateAccountIndicator();
            pairingPollTimer.Interval = TimeSpan.FromSeconds(5);
            pairingPollTimer.Tick += PollPairingStatus;

            powerHourTimer.Interval = TimeSpan.FromSeconds(1);
            powerHourTimer.Tick += PowerHourTimer_Tick;
            powerShuffleAnimTimer.Interval = TimeSpan.FromMilliseconds(55);
            powerShuffleAnimTimer.Tick += PowerShuffleAnimTimer_Tick;

            // Live bottom date and time ticker
            var clockTimer = new DispatcherTimer { Interval = TimeSpan.FromSeconds(1) };
            clockTimer.Tick += (s, e) => {
                if (BottomDateTime != null)
                {
                    BottomDateTime.Text = DateTime.Now.ToString("ddd, MMM d • h:mm tt").ToUpperInvariant();
                }
            };
            clockTimer.Start();

            // OLED Burn-in Protection Screensaver: 3 minutes idle
            oledTimer.Interval = TimeSpan.FromMinutes(3);
            oledTimer.Tick += (s, e) => {
                var activePlayer = isPlayerBActive ? mediaB : media;
                var state = activePlayer.PlaybackSession.PlaybackState;
                if (IsExperimentalSection(currentSection) || isMinuteBumperPlaying ||
                    state == MediaPlaybackState.Playing ||
                    state == MediaPlaybackState.Opening ||
                    state == MediaPlaybackState.Buffering)
                {
                    return;
                }
                OledScreenSaver.Visibility = Visibility.Visible;
                oledTimer.Stop();
            };
            oledTimer.Start();
            if (BottomDateTime != null) BottomDateTime.Text = DateTime.Now.ToString("ddd, MMM d • h:mm tt").ToUpperInvariant();

            // Big-screen TV cinema timer: 10s idle timeout dims chrome for cinematic viewing
            guideTimer.Interval = TimeSpan.FromSeconds(10);
            guideTimer.Tick += (s, e) => {
                guideTimer.Stop();
                if (GuideDock != null && !Player.IsFullWindow)
                {
                    GuideDock.Visibility = Visibility.Collapsed;
                }
                if (TopHeader != null)
                {
                    TopHeader.Opacity = 0.25;
                }
            };

            PointerMoved += (s, e) => {
                ResetScreenSaver();
                WakeGuide();
            };
            AddHandler(KeyDownEvent, new Windows.UI.Xaml.Input.KeyEventHandler(
                (s, e) => ResetScreenSaver()), true);

            Window.Current.CoreWindow.Activated += WindowActivated;
            bumperTimer.Tick += PollBumpers;
            bumperTimer.Start();
            AddHandler(KeyDownEvent, new KeyEventHandler(HandleSectionKeys), true);

            KeyDown += (s, e) => {
                if (e.Key == Windows.System.VirtualKey.GamepadX || e.Key == Windows.System.VirtualKey.X)
                {
                    WakeGuide();
                    ToggleSaveCurrent();
                }
                else if (e.Key == Windows.System.VirtualKey.GamepadY || e.Key == Windows.System.VirtualKey.Y)
                {
                    WakeGuide();
                    if (PairingOverlay != null && PairingOverlay.Visibility == Visibility.Visible && SavedStore.IsPaired)
                    {
                        SavedStore.AccessToken = null;
                        SavedStore.AccountHandle = null;
                        UpdateAccountIndicator();
                        StartPairingFlow();
                        e.Handled = true;
                        return;
                    }
                    OpenPairingOverlay();
                    e.Handled = true;
                }
                else if (e.Key == Windows.System.VirtualKey.GamepadB || e.Key == Windows.System.VirtualKey.B)
                {
                    // NEVER CLOSE APP ON B BUTTON
                    e.Handled = true;
                    HandleBackNavigation();
                }
                else if (e.Key == Windows.System.VirtualKey.GamepadRightTrigger)
                {
                    CycleSection(1);
                    e.Handled = true;
                }
                else if (e.Key == Windows.System.VirtualKey.GamepadLeftTrigger)
                {
                    CycleSection(-1);
                    e.Handled = true;
                }
                else if (e.Key == Windows.System.VirtualKey.GamepadDPadDown || e.Key == Windows.System.VirtualKey.Down)
                {
                    WakeGuide();
                    if (currentSection == AppSection.Channels)
                    {
                        if (GuideDock != null && GuideDock.Visibility != Visibility.Visible)
                        {
                            GuideDock.Visibility = Visibility.Visible;
                        }
                        Channels.Focus(FocusState.Keyboard);
                    }
                }
                else if (e.Key == Windows.System.VirtualKey.R)
                {
                    if (lastWatchedChannel != null)
                    {
                        if (currentSection != AppSection.Channels) SetSection(AppSection.Channels);
                        PlayChannel(lastWatchedChannel);
                    }
                    e.Handled = true;
                }
                else if (e.Key == Windows.System.VirtualKey.Number1)
                {
                    SetSection(AppSection.Channels);
                    e.Handled = true;
                }
                else if (e.Key == Windows.System.VirtualKey.Number2)
                {
                    SetSection(AppSection.OnDemand);
                    e.Handled = true;
                }
                else if (e.Key == Windows.System.VirtualKey.Number3)
                {
                    SetSection(AppSection.Music);
                    e.Handled = true;
                }
                                else if (e.Key == Windows.System.VirtualKey.GamepadRightThumbstickButton || e.Key == Windows.System.VirtualKey.O)
                {
                    if (StatsOverlay != null)
                    {
                        StatsOverlay.Visibility = StatsOverlay.Visibility == Visibility.Visible ? Visibility.Collapsed : Visibility.Visible;
                    }
                    e.Handled = true;
                }
                else if (e.Key == Windows.System.VirtualKey.GamepadLeftThumbstickButton || e.Key == Windows.System.VirtualKey.Z)
                {
                    if (Player != null)
                    {
                        Player.Stretch = Player.Stretch == Stretch.UniformToFill ? Stretch.Uniform : Stretch.UniformToFill;
                    }
                    e.Handled = true;
                }
                else if (e.Key == Windows.System.VirtualKey.GamepadMenu || e.Key == Windows.System.VirtualKey.M)
                {
                    if (BottomDateTime != null)
                    {
                        BottomDateTime.Visibility = BottomDateTime.Visibility == Visibility.Visible
                            ? Visibility.Collapsed
                            : Visibility.Visible;
                    }
                    e.Handled = true;
                }
                else if (e.Key == Windows.System.VirtualKey.Number4)
                {
                    SetSection(AppSection.Radio);
                    e.Handled = true;
                }
                else if (e.Key == Windows.System.VirtualKey.Number5 || e.Key == Windows.System.VirtualKey.Number6)
                {
                    SetSection(AppSection.Library);
                    e.Handled = true;
                }
                else
                {
                    WakeGuide();
                }
            };
        }

        private void WindowActivated(CoreWindow sender, Windows.UI.Core.WindowActivatedEventArgs args)
        {
            windowActive = args.WindowActivationState != CoreWindowActivationState.Deactivated;
        }

        private void PollBumpers(object sender, object args)
        {
            const GamepadButtons mask = GamepadButtons.LeftShoulder | GamepadButtons.RightShoulder;
            var pressed = GamepadButtons.None;
            foreach (var gamepad in Gamepad.Gamepads)
            {
                pressed |= gamepad.GetCurrentReading().Buttons & mask;
            }

            var newlyPressed = pressed & ~previousBumpers;
            previousBumpers = pressed;
            if (!windowActive || !Window.Current.Visible) return;

            if (newlyPressed == GamepadButtons.LeftShoulder) CycleSection(-1);
            if (newlyPressed == GamepadButtons.RightShoulder) CycleSection(1);
        }

        private void HandleSectionKeys(object sender, KeyRoutedEventArgs e)
        {
            int direction;
            switch (e.Key)
            {
                case Windows.System.VirtualKey.PageUp:
                    direction = -1;
                    break;
                case Windows.System.VirtualKey.PageDown:
                    direction = 1;
                    break;
                default:
                    return;
            }

            e.Handled = true;
            if (!e.KeyStatus.WasKeyDown) CycleSection(direction);
        }

        private static bool IsExperimentalSection(AppSection section) =>
            section == AppSection.Karaoke || section == AppSection.OddAir;

        private AppSection sectionBeforeExperimental = AppSection.Channels;

        private void CycleSection(int direction)
        {
            friendsDialog?.Hide();
            ResetScreenSaver();
            if (PairingOverlay.Visibility == Visibility.Visible) ClosePairingOverlay();
            if (Player.IsFullWindow) Player.IsFullWindow = false;

            var sections = new[] { AppSection.Channels, AppSection.OnDemand, AppSection.Music, AppSection.Radio, AppSection.Library };
            int idx = Array.IndexOf(sections, IsExperimentalSection(currentSection) ? sectionBeforeExperimental : currentSection);
            int next = idx >= 0 ? (idx + direction + sections.Length) % sections.Length
                : Array.IndexOf(sections, direction > 0 ? AppSection.Library : AppSection.Radio);
            SetSection(sections[next]);

            var tabs = new[] { TabChannels, TabOnDemand, TabMusic, TabRadio, TabLibrary };
            tabs[next].Focus(FocusState.Programmatic);
        }

        private void HandleBackNavigation()
        {
            if (friendsDialog != null)
            {
                friendsDialog.Hide();
                return;
            }

            ResetScreenSaver();
            var now = DateTime.Now;
            if ((now - lastBackPressTime).TotalMilliseconds < 450)
            {
                // Double-tap B: Instant reset to Channel 101 root
                SetSection(AppSection.Channels);
                if (Channels.ItemsSource is System.Collections.IList chs && chs.Count > 0)
                {
                    Channels.SelectedIndex = 0;
                }
                WakeGuide();
                return;
            }
            lastBackPressTime = now;
            if (PowerShuffleOverlay != null && PowerShuffleOverlay.Visibility == Visibility.Visible)
            {
                bool resumeShuffle = isPowerShuffleAnimating;
                DismissPowerOverlay();
                if (resumeShuffle) StartPowerHourRound(pendingNextPowerIndex);
                return;
            }
            // 1. Close pairing overlay if open
            if (PairingOverlay != null && PairingOverlay.Visibility == Visibility.Visible)
            {
                ClosePairingOverlay();
                return;
            }

            if (IsExperimentalSection(currentSection))
            {
                SetSection(sectionBeforeExperimental);
                return;
            }

            // 2. Exit fullscreen if in fullscreen
            if (Player.IsFullWindow)
            {
                Player.IsFullWindow = false;
                WakeGuide();
                return;
            }

            // 3. Return to Live TV if in another section (On Demand / Music / Radio)
            if (currentSection != AppSection.Channels)
            {
                SetSection(AppSection.Channels);
                return;
            }

            // 4. Wake guide if collapsed
            if (GuideDock != null && GuideDock.Visibility != Visibility.Visible)
            {
                WakeGuide();
                return;
            }

            // 5. Already at root Live TV with guide visible:
            // NEVER let OS terminate app. Guide user gracefully.
            Status.Text = "Press the Xbox Guide button on your controller to exit to Dashboard.";
            WakeGuide();
        }

        private void ResetScreenSaver()
        {
            OledScreenSaver.Visibility = Visibility.Collapsed;
            oledTimer.Stop();
            oledTimer.Start();
        }

        private void WakeGuide()
        {
            if (currentSection == AppSection.PowerHour || IsExperimentalSection(currentSection))
            {
                return;
            }
            if (GuideDock != null && GuideDock.Visibility != Visibility.Visible)
            {
                GuideDock.Visibility = Visibility.Visible;
            }
            if (TopHeader != null && TopHeader.Opacity < 1.0)
            {
                TopHeader.Opacity = 1.0;
            }
            guideTimer.Stop();
            guideTimer.Start();
        }

        private static Windows.UI.Xaml.Media.ImageSource ChannelArtwork(List<Video> videos)
        {
            var thumbnail = videos?.FirstOrDefault(v => !string.IsNullOrEmpty(v.Thumbnail))?.Thumbnail;
            if (string.IsNullOrEmpty(thumbnail)) return null;
            try { return new Windows.UI.Xaml.Media.Imaging.BitmapImage(new Uri(thumbnail)); }
            catch { return null; }
        }

        // Section Navigation Button Click Handlers
        private void TabChannels_Click(object sender, RoutedEventArgs e) => SetSection(AppSection.Channels);
        private void TabOnDemand_Click(object sender, RoutedEventArgs e) => SetSection(AppSection.OnDemand);
        private void TabMusic_Click(object sender, RoutedEventArgs e) => SetSection(AppSection.Music);
        private void TabRadio_Click(object sender, RoutedEventArgs e) => SetSection(AppSection.Radio);
        private void OpenPowerHour_Click(object sender, RoutedEventArgs e) => SetSection(AppSection.PowerHour);
        private void OpenExperimentalOddAir_Click(object sender, RoutedEventArgs e) => SetSection(AppSection.OddAir);
        private void OpenExperimentalKaraoke_Click(object sender, RoutedEventArgs e) => SetSection(AppSection.Karaoke);
        private void TabLibrary_Click(object sender, RoutedEventArgs e) => SetSection(AppSection.Library);
        private void SaveClicked(object sender, RoutedEventArgs e) => ToggleSaveCurrent();
        private void AccountClicked(object sender, RoutedEventArgs e) => OpenPairingOverlay();
        private void ReshufflePowerHour_Click(object sender, RoutedEventArgs e)
        {
            DismissPowerOverlay();
            HidePowerMinuteBumper();
            powerHourTimer.Stop();
            (isPlayerBActive ? mediaB : media).Pause();
            preloadedPowerIndex = -1;
            BuildPowerHourDeck();
            Programs.ItemsSource = null;
            Programs.ItemsSource = powerHourClips;
            if (powerHourClips.Count > 0)
            {
                TriggerPowerShuffleAnimation(false, 0);
            }
        }
        private void NextPowerClip_Click(object sender, RoutedEventArgs e) => AdvancePowerHourClip();
        private void DismissPowerOverlay_Click(object sender, RoutedEventArgs e) => DismissPowerOverlay();

        private Dictionary<string, Video> LibraryCatalog()
        {
            var catalogById = new Dictionary<string, Video>();
            foreach (var v in onDemandVideos)
                if (!string.IsNullOrEmpty(v.Id) && !catalogById.ContainsKey(v.Id)) catalogById[v.Id] = v;
            foreach (var ch in allChannels)
                if (ch.Videos != null)
                    foreach (var v in ch.Videos)
                        if (!string.IsNullOrEmpty(v.Id) && !catalogById.ContainsKey(v.Id)) catalogById[v.Id] = v;
            foreach (var v in musicTracks)
                if (!string.IsNullOrEmpty(v.Id) && !catalogById.ContainsKey(v.Id)) catalogById[v.Id] = v;
            foreach (var v in radioTracks)
                if (!string.IsNullOrEmpty(v.Id) && !catalogById.ContainsKey(v.Id)) catalogById[v.Id] = v;

            return catalogById;
        }

        private List<Video> BuildLibraryItems()
        {
            var catalogById = LibraryCatalog();
            var resolved = new List<Video>();
            foreach (var savedId in SavedStore.OrderedIds)
            {
                if (catalogById.TryGetValue(savedId, out var match))
                    resolved.Add(match);
            }
            return resolved;
        }

        private void RefreshAllSavedBadges()
        {
            foreach (var v in onDemandVideos) v.NotifySavedChanged();
            foreach (var ch in allChannels)
                if (ch.Videos != null)
                    foreach (var v in ch.Videos) v.NotifySavedChanged();
            foreach (var v in musicTracks) v.NotifySavedChanged();
            foreach (var v in radioTracks) v.NotifySavedChanged();
            foreach (var v in powerHourClips) v.NotifySavedChanged();
            UpdateLibraryTabLabel();
        }

        private void UpdateLibraryTabLabel()
        {
            int count = BuildLibraryItems().Count;
            if (TabLibrary != null)
                TabLibrary.Content = count > 0 ? $"MY LIST ({count})" : "MY LIST";
            if (HeroLibraryButtonText != null)
                HeroLibraryButtonText.Text = count > 0 ? $"MY LIST ({count})" : "MY LIST";
        }

        private void PopulateLibrarySection(bool autoPlayFirst)
        {
            libraryVideos.Clear();
            libraryVideos.AddRange(BuildLibraryItems());
            UpdateLibraryTabLabel();

            Channels.Visibility = Visibility.Collapsed;
            if (GuideSectionLabel != null)
                GuideSectionLabel.Text = SavedStore.IsPaired ? "MY LIST · SYNCED WITH AHOY ID" : "MY LIST · SAVED ON THIS XBOX";

            if (libraryVideos.Count > 0)
            {
                if (EmptyLibraryPanel != null) EmptyLibraryPanel.Visibility = Visibility.Collapsed;
                Programs.Visibility = Visibility.Visible;
                Programs.ItemsSource = null;
                Programs.ItemsSource = libraryVideos;
                GuideHeader.Text = $"MY LIST • {libraryVideos.Count} SAVED {(libraryVideos.Count == 1 ? "ITEM" : "ITEMS")}";
                if (autoPlayFirst && (currentPlayingVideo == null || !libraryVideos.Any(v => v.Id == currentPlayingVideo.Id)))
                {
                    PlayVideo(libraryVideos[0]);
                }
                else
                {
                    var heroTarget = focusedShelfVideo != null && libraryVideos.Contains(focusedShelfVideo) ? focusedShelfVideo : libraryVideos[0];
                    HeaderChannel.Text = "MY LIST";
                    NowPlaying.Text = heroTarget.Title;
                    HeaderNowPlaying.Text = $"{heroTarget.Title} • {heroTarget.Host}";
                    Status.Text = "Select any saved video or track with [A] to play, or press [X] to remove.";
                    UpdateSaveStatus(heroTarget.Id);
                }
            }
            else
            {
                Programs.Visibility = Visibility.Collapsed;
                if (EmptyLibraryPanel != null) EmptyLibraryPanel.Visibility = Visibility.Visible;
                GuideHeader.Text = "MY LIST • 0 SAVED ITEMS";
                HeaderChannel.Text = "MY LIST";
                NowPlaying.Text = "Your Library";
                HeaderNowPlaying.Text = SavedStore.IsPaired ? "Synced with your AHOY ID" : "Press [Y] to pair your AHOY ID";
                Status.Text = "Press [X] or select '+ MY LIST' on any show, film, or song to save it here.";
                UpdateSaveStatus(currentPlayingVideo?.Id);
            }
        }

        private async System.Threading.Tasks.Task SyncAndRefreshLibraryAsync()
        {
            if (!SavedStore.IsPaired) return;
            await SavedStore.SyncLibraryAsync();
            RefreshAllSavedBadges();
            if (currentSection == AppSection.Library)
            {
                PopulateLibrarySection(false);
            }
        }

        public void SetSection(AppSection sec)
        {
            bool wasExperimental = IsExperimentalSection(currentSection);
            bool isExperimental = IsExperimentalSection(sec);
            if (wasExperimental && !isExperimental)
            {
                ExperimentalPanel.Visibility = Visibility.Collapsed;
                ExperimentalView.NavigateToString("");
                ResetScreenSaver();
            }
            bool leavingPower = currentSection == AppSection.PowerHour && sec != AppSection.PowerHour;
            if (isExperimental && !wasExperimental) sectionBeforeExperimental = currentSection;
            bool sectionChanged = currentSection != sec;
            currentSection = sec;
            focusedShelfVideo = null;

            // Highlight active tab pill
            TabChannels.Background = sec == AppSection.Channels ? accentBrush : inactiveBrush;
            TabChannels.Foreground = sec == AppSection.Channels ? whiteBrush : grayBrush;
            TabChannels.BorderBrush = sec == AppSection.Channels ? accentBrush : tabBorderBrush;

            TabOnDemand.Background = sec == AppSection.OnDemand ? accentBrush : inactiveBrush;
            TabOnDemand.Foreground = sec == AppSection.OnDemand ? whiteBrush : grayBrush;
            TabOnDemand.BorderBrush = sec == AppSection.OnDemand ? accentBrush : tabBorderBrush;

            TabMusic.Background = sec == AppSection.Music ? accentBrush : inactiveBrush;
            TabMusic.Foreground = sec == AppSection.Music ? whiteBrush : grayBrush;
            TabMusic.BorderBrush = sec == AppSection.Music ? accentBrush : tabBorderBrush;

            TabRadio.Background = sec == AppSection.Radio ? accentBrush : inactiveBrush;
            TabRadio.Foreground = sec == AppSection.Radio ? whiteBrush : grayBrush;
            TabRadio.BorderBrush = sec == AppSection.Radio ? accentBrush : tabBorderBrush;

            if (TabLibrary != null)
            {
                TabLibrary.Background = sec == AppSection.Library ? accentBrush : inactiveBrush;
                TabLibrary.Foreground = sec == AppSection.Library ? whiteBrush : grayBrush;
                TabLibrary.BorderBrush = sec == AppSection.Library ? accentBrush : tabBorderBrush;
            }
            if (EmptyLibraryPanel != null) EmptyLibraryPanel.Visibility = Visibility.Collapsed;

            bool isPower = sec == AppSection.PowerHour;
            if (isPower || isExperimental)
            {
                guideTimer.Stop();
                TopHeader.Opacity = 1;
            }
            PowerControls.Visibility = isPower ? Visibility.Visible : Visibility.Collapsed;
            if (HeroInfoPanel != null) HeroInfoPanel.Visibility = (isPower || isExperimental) ? Visibility.Collapsed : Visibility.Visible;
            if (GuideDock != null && (isPower || isExperimental)) GuideDock.Visibility = Visibility.Collapsed;
            if (leavingPower)
            {
                powerHourTimer.Stop();
                HidePowerMinuteBumper();
                DismissPowerOverlay();
                preloadedPowerIndex = -1;
                media.Pause();
                mediaB.Pause();
                mediaB.Source = null;
                isPlayerBActive = false;
                PlayerB.Opacity = 0;
                Player.Opacity = 1;
            }

            switch (sec)
            {
                case AppSection.Channels:
                    if (GuideSectionLabel != null) GuideSectionLabel.Text = "CHANNELS · 4 CANONICAL PILLARS";
                    Channels.Visibility = Visibility.Visible;
                    Programs.Visibility = Visibility.Collapsed;
                    Channels.ItemsSource = allChannels;
                    if (playingChannel == null && allChannels.Count > 0)
                    {
                        playingChannel = allChannels.FirstOrDefault();
                    }
                    if (playingChannel != null)
                    {
                        Programs.ItemsSource = playingChannel.Videos;
                        GuideHeader.Text = $"{playingChannel.Name.ToUpperInvariant()} • SCHEDULE";
                        PlayCurrent();
                    }
                    break;

                case AppSection.OnDemand:
                    if (GuideSectionLabel != null) GuideSectionLabel.Text = "ON DEMAND · INDIE FILMS & SHOWS";
                    Channels.Visibility = Visibility.Collapsed;
                    Programs.Visibility = Visibility.Visible;
                    GuideHeader.Text = $"ON DEMAND VIDEO • {onDemandVideos.Count} INDIE FILMS & SHOWS";
                    Programs.ItemsSource = onDemandVideos;
                    if (onDemandVideos.Count > 0)
                    {
                        PlayVideo(onDemandVideos[0]);
                    }
                    break;

                case AppSection.Music:
                    if (GuideSectionLabel != null) GuideSectionLabel.Text = "MUSIC · TRACKS & SESSIONS";
                    Channels.Visibility = Visibility.Collapsed;
                    Programs.Visibility = Visibility.Visible;
                    GuideHeader.Text = $"MUSIC • {musicTracks.Count} AHOY TRACKS & ALBUMS";
                    Programs.ItemsSource = musicTracks;
                    if (musicTracks.Count > 0)
                    {
                        PlayVideo(musicTracks[0]);
                    }
                    break;

                case AppSection.Radio:
                    if (GuideSectionLabel != null) GuideSectionLabel.Text = "RADIO · CONTINUOUS STREAM";
                    Channels.Visibility = Visibility.Collapsed;
                    Programs.Visibility = Visibility.Visible;
                    GuideHeader.Text = $"{radioStationName.ToUpperInvariant()} • {radioTracks.Count} TRACKS IN ROTATION";
                    Programs.ItemsSource = radioTracks;
                    if (radioTracks.Count > 0)
                    {
                        PlayRadio();
                    }
                    break;

                case AppSection.PowerHour:
                    if (GuideSectionLabel != null) GuideSectionLabel.Text = "POWER HOUR · 60 RANDOM 1-MINUTE CHUNKS";
                    Channels.Visibility = Visibility.Collapsed;
                    Programs.Visibility = Visibility.Visible;
                    if (powerHourClips.Count == 0)
                    {
                        BuildPowerHourDeck();
                    }
                    GuideHeader.Text = $"POWER HOUR • {powerHourClips.Count} SHUFFLED 1-MIN CUTS";
                    Programs.ItemsSource = null;
                    Programs.ItemsSource = powerHourClips;
                    PowerNextButton.IsEnabled = powerHourClips.Count > 0;
                    PowerReshuffleButton.IsEnabled = powerHourClips.Count > 0;
                    PowerClipStatus.Text = "NO CLIPS AVAILABLE";
                    PowerClipTitle.Text = "";
                    if (powerHourClips.Count > 0)
                    {
                        StartPowerHourRound(powerHourIndex >= 0 && powerHourIndex < powerHourClips.Count ? powerHourIndex : 0);
                    }
                    break;

                case AppSection.Karaoke:
                case AppSection.OddAir:
                    if (!sectionChanged) break;
                    if (Player.IsFullWindow) Player.IsFullWindow = false;
                    media.Source = null;
                    if (mediaB != null) mediaB.Source = null;
                    ExperimentalPanel.Visibility = Visibility.Visible;
                    string page = sec == AppSection.OddAir ? "odd-air/index.html?xbox=1" : "karaoke.html";
                    ExperimentalView.Navigate(new Uri("ms-appx-web:///Web/" + page));
                    if (sec == AppSection.OddAir) ExperimentalView.Focus(FocusState.Programmatic);
                    break;

                case AppSection.Library:
                    PopulateLibrarySection(true);
                    _ = SyncAndRefreshLibraryAsync();
                    break;
            }

            WakeGuide();
        }

        private async void LoadCatalog(object sender, RoutedEventArgs e)
        {
            try
            {
                // Fetch independent public feeds concurrently; retain cached or bundled data on failure.
                var file = await StorageFile.GetFileFromApplicationUriAsync(new Uri("ms-appx:///Data/catalog.json"));
                var root = JsonObject.Parse(await FileIO.ReadTextAsync(file));
                var videoTask = PublishedVideoCatalog.LoadAsync();
                var musicTask = PublishedMediaCatalog.LoadAsync("/api/music", "music-api-v1.json",
                    data => PublishedMediaCatalog.Audio(data.GetNamedArray("tracks"), false));
                var radioTask = PublishedMediaCatalog.LoadAsync("/api/radio/live", "radio-api-v1.json",
                    data => { PublishedMediaCatalog.Audio(data.GetNamedArray("items"), true); data.GetNamedObject("station").GetNamedNumber("epoch_ms"); });
                var channelsTask = PublishedMediaCatalog.LoadAsync("/api/live-tv/channels", "channels-api-v1.json",
                    data => PublishedMediaCatalog.Channels(data));
                await System.Threading.Tasks.Task.WhenAll(videoTask, musicTask, radioTask, channelsTask);
                var publishedVideos = await videoTask;
                if (publishedVideos != null) root["videos"] = publishedVideos;

                // 1. Parse On Demand Videos
                var rawVideos = root.GetNamedArray("videos").Select(value => {
                    var row = value.GetObject();
                    var rawThumb = row.ContainsKey("thumbnail") ? row.GetNamedString("thumbnail", "") : "";
                    if (!string.IsNullOrEmpty(rawThumb) && rawThumb.StartsWith("/"))
                        rawThumb = "https://app.ahoy.ooo" + rawThumb;
                    else if (string.IsNullOrEmpty(rawThumb))
                        rawThumb = "https://storage.googleapis.com/ahoy-videos/wintergreen-sessions/web/thumbnails/H6iranjvsNI.jpg";

                    string durationStr = "";
                    if (row.ContainsKey("duration"))
                    {
                        var dVal = row.GetNamedValue("duration");
                        if (dVal.ValueType == JsonValueType.String) durationStr = dVal.GetString();
                    }
                    string descStr = row.ContainsKey("description") ? row.GetNamedString("description", "") : "";

                    return new Video {
                        Id = row.GetNamedString("id", Guid.NewGuid().ToString()),
                        Title = row.GetNamedString("title", "Untitled"),
                        Host = row.GetNamedString("host", "Ahoy"),
                        Description = descStr,
                        Duration = durationStr,
                        Url = row.GetNamedString("url", ""),
                        Thumbnail = rawThumb,
                        Category = row.GetNamedString("category", ""),
                        Tags = row.ContainsKey("tags") ? row.GetNamedArray("tags").Select(t => t.GetString()).ToList() : new List<string>()
                    };
                }).Where(v => Uri.TryCreate(v.Url, UriKind.Absolute, out var uri) && uri.Scheme == "https").ToList();

                onDemandVideos.Clear();
                onDemandVideos.AddRange(rawVideos);

                // 2. Parse Channels
                var liveShowsVids = rawVideos.Where(v => v.Category == "live show" || v.Tags.Contains("wintergreen-sessions") || v.Tags.Contains("live") || v.Title.ToLowerInvariant().Contains("whatnot")).ToList();
                var musicVids = rawVideos.Where(v => v.Tags.Contains("music-video") || v.Tags.Contains("music") || v.Category == "music").ToList();
                var filmVids = rawVideos.Where(v => v.Category == "film" || v.Category == "skating" || v.Tags.Contains("skating") || v.Tags.Contains("short-film")).ToList();
                var miscVids = rawVideos;

                allChannels.Clear();
                allChannels.Add(new Channel { Number = "101", Name = "Live Shows", Tagline = "Wintergreen Sessions & Concerts", Videos = liveShowsVids, Artwork = ChannelArtwork(liveShowsVids) });
                allChannels.Add(new Channel { Number = "102", Name = "Music Videos", Tagline = "Premieres & Soundscapes", Videos = musicVids, Artwork = ChannelArtwork(musicVids) });
                allChannels.Add(new Channel { Number = "103", Name = "Films & Skate", Tagline = "Skate Tapes & Documentaries", Videos = filmVids, Artwork = ChannelArtwork(filmVids) });
                allChannels.Add(new Channel { Number = "104", Name = "The Mix 24/7", Tagline = "24/7 Round-Robin Eclectic Stream", Videos = miscVids, Artwork = ChannelArtwork(miscVids) });

                var publishedChannels = await channelsTask;
                if (publishedChannels != null)
                {
                    allChannels.Clear();
                    allChannels.AddRange(PublishedMediaCatalog.Channels(publishedChannels));
                    allChannels.Sort((left, right) => string.CompareOrdinal(left.Number, right.Number));
                    foreach (var channel in allChannels) channel.Artwork = ChannelArtwork(channel.Videos);
                }

                musicTracks.Clear();
                var publishedMusic = await musicTask;
                musicTracks.AddRange(PublishedMediaCatalog.Audio(publishedMusic != null
                    ? publishedMusic.GetNamedArray("tracks") : root.GetNamedArray("music", new JsonArray()), false));

                radioTracks.Clear();
                var publishedRadio = await radioTask;
                hasRadioManifest = publishedRadio != null;
                if (hasRadioManifest)
                {
                    radioEpochMs = publishedRadio.GetNamedObject("station").GetNamedNumber("epoch_ms");
                    radioStationName = PublishedVideoCatalog.Text(publishedRadio.GetNamedObject("station"), "name", "Ahoy Radio");
                    radioTracks.AddRange(PublishedMediaCatalog.Audio(publishedRadio.GetNamedArray("items"), true));
                }
                else
                    radioTracks.AddRange(PublishedMediaCatalog.Audio(root.GetNamedArray("radio", new JsonArray()), true));

                // Initialize Channels view
                Channels.ItemsSource = allChannels;
                Channels.SelectedIndex = allChannels.Count > 0 ? 0 : -1;
                if (currentSection == AppSection.Channels) Channels.Focus(FocusState.Programmatic);
                UpdateLibraryTabLabel();
                _ = SyncAndRefreshLibraryAsync();

                // Auto-Play Channel 101 immediately (Pluto TV live clock sync)
                playingChannel = allChannels.FirstOrDefault();
                var (initIdx, initOffset) = GetLiveSyncPosition(playingChannel);
                playingIndex = initIdx;
                if (currentSection == AppSection.Channels)
                {
                    Programs.ItemsSource = playingChannel?.Videos;
                    PlayCurrent(initOffset);
                }
            }
            catch (Exception)
            {
                Status.Text = "The catalog could not load. Close and reopen Ahoy to retry.";
            }
        }

        private (int index, double offsetSeconds) GetLiveSyncPosition(Channel channel)
        {
            if (channel == null || channel.Videos == null || channel.Videos.Count == 0) return (0, 0);
            double totalCycle = 0;
            var durations = new double[channel.Videos.Count];
            for (int i = 0; i < channel.Videos.Count; i++)
            {
                durations[i] = ParseDurationSeconds(channel.Videos[i].Duration);
                totalCycle += durations[i];
            }
            if (totalCycle <= 0) return (0, 0);

            double nowSec = DateTime.UtcNow.TimeOfDay.TotalSeconds % totalCycle;
            double accumulated = 0;
            for (int i = 0; i < channel.Videos.Count; i++)
            {
                if (nowSec >= accumulated && nowSec < accumulated + durations[i])
                {
                    return (i, nowSec - accumulated);
                }
                accumulated += durations[i];
            }
            return (0, 0);
        }

        private static double ParseDurationSeconds(string dur)
        {
            if (string.IsNullOrEmpty(dur)) return 240.0;
            var parts = dur.Split(':');
            if (parts.Length == 2 && double.TryParse(parts[0], out var m) && double.TryParse(parts[1], out var s))
                return m * 60.0 + s;
            if (parts.Length == 3 && double.TryParse(parts[0], out var h) && double.TryParse(parts[1], out var m2) && double.TryParse(parts[2], out var s2))
                return h * 3600.0 + m2 * 60.0 + s2;
            return 240.0;
        }

        private void ChannelChanged(object sender, SelectionChangedEventArgs e)
        {
            if (currentSection == AppSection.Channels && Channels.SelectedItem is Channel channel)
            {
                GuideHeader.Text = $"{channel.Name.ToUpperInvariant()} • SCHEDULE ({channel.Videos.Count} IN ROTATION)";
                HeaderChannel.Text = $"CH {channel.Number} • {channel.Name.ToUpperInvariant()}";
                if (channel.Videos.Count > 0)
                {
                    var (previewIndex, _) = GetLiveSyncPosition(channel);
                    var preview = channel.Videos[previewIndex];
                    NowPlaying.Text = preview.Title;
                    HeaderNowPlaying.Text = $"{preview.Title} ({preview.Host})";
                    Status.Text = $"{channel.Name} · {preview.Host} · Select to tune";
                }
                else
                {
                    NowPlaying.Text = channel.Name;
                    Status.Text = "Empty queue. Press [X] on any video to add it.";
                    HeaderNowPlaying.Text = "Empty Queue";
                }
            }
        }

        private void ChannelClicked(object sender, ItemClickEventArgs e)
        {
            if (e.ClickedItem is Channel channel)
            {
                PlayChannel(channel);
            }
        }

        private void PlayChannel(Channel channel)
        {
            if (channel.Videos.Count == 0) return;

            if (playingChannel != null && playingChannel != channel) lastWatchedChannel = playingChannel;
            playingChannel = channel;
            var (syncIdx, syncOffset) = GetLiveSyncPosition(channel);
            playingIndex = syncIdx;
            Programs.ItemsSource = channel.Videos;
            PlayCurrent(syncOffset);
            Player.IsFullWindow = true;
            if (GuideDock != null) GuideDock.Visibility = Visibility.Collapsed;
        }

        private void PlayClicked(object sender, ItemClickEventArgs e)
        {
            if (e.ClickedItem is Video video)
            {
                if (currentSection == AppSection.Channels && Channels.SelectedItem is Channel channel)
                {
                    playingChannel = channel;
                    playingIndex = channel.Videos.IndexOf(video);
                    if (playingIndex < 0) playingIndex = 0;
                    PlayCurrent(0);
                }
                else if (currentSection == AppSection.PowerHour)
                {
                    int phIdx = powerHourClips.IndexOf(video);
                    if (phIdx < 0) phIdx = 0;
                    StartPowerHourRound(phIdx);
                }
                else
                {
                    PlayVideo(video);
                }
                Player.IsFullWindow = true;
                if (GuideDock != null) GuideDock.Visibility = Visibility.Collapsed;
            }
        }

        private void PlayCurrent(double seekSeconds = 0)
        {
            if (playingChannel == null || playingChannel.Videos.Count == 0) return;
            var video = playingChannel.Videos[playingIndex];
            currentPlayingVideo = video;
            NowPlaying.Text = video.Title;
            HeaderChannel.Text = $"CH {playingChannel.Number} • {playingChannel.Name.ToUpperInvariant()}";
            HeaderNowPlaying.Text = $"{video.Title} ({video.Host})";
            Status.Text = $"{playingChannel.Name} · {video.Host} · Live broadcast active";
            UpdateSaveStatus(video.Id);

            try
            {
                if (!string.IsNullOrEmpty(video.Thumbnail))
                {
                    Player.PosterSource = new Windows.UI.Xaml.Media.Imaging.BitmapImage(new Uri(video.Thumbnail));
                }
                pendingSeekSeconds = seekSeconds;
                media.Source = MediaSource.CreateFromUri(new Uri(video.Url));
                media.Play();
                WakeGuide();
            }
            catch (Exception)
            {
                Status.Text = "Reconnecting to live queue...";
            }
        }

        private void MediaOpened(MediaPlayer sender, object args)
        {
            var seek = pendingSeekSeconds;
            pendingSeekSeconds = 0;
            if (seek > 0 && sender.PlaybackSession.CanSeek)
                sender.PlaybackSession.Position = TimeSpan.FromSeconds(seek);
        }

        private void MediaBOpened(MediaPlayer sender, object args)
        {
            var seek = pendingSeekSecondsB;
            pendingSeekSecondsB = 0;
            if (seek > 0 && sender.PlaybackSession.CanSeek)
                sender.PlaybackSession.Position = TimeSpan.FromSeconds(seek);
        }

        private static string FormatClock(double seconds)
        {
            int sec = Math.Max(0, (int)Math.Floor(seconds));
            return $"{sec / 60}:{sec % 60:D2}";
        }

        private static bool IsExcludedFromPowerHour(Video v)
        {
            if (v == null) return true;
            var hay = $"{v.Id} {v.Title} {v.Host} {v.Url} {v.Category} {(v.Tags != null ? string.Join(" ", v.Tags) : "")}".ToLowerInvariant();
            return hay.Contains("g-dub") || hay.Contains("disc-golf") || hay.Contains("disc golf") || hay.Contains("discraft") || hay.Contains("greg weese") || hay.Contains("greg-weese")
                || hay.Contains("poets-and-friends") || hay.Contains("poets & friends")
                || hay.Contains("poets and friends") || hay.Contains("/live/poets/");
        }

        private void BuildPowerHourDeck()
        {
            powerHourClips.Clear();
            var pool = new List<Video>();
            var seenUrls = new HashSet<string>();

            foreach (var v in onDemandVideos)
                if (!string.IsNullOrEmpty(v.Url) && !IsExcludedFromPowerHour(v) && seenUrls.Add(v.Url)) pool.Add(v);
            foreach (var ch in allChannels)
                if (ch.Videos != null)
                    foreach (var v in ch.Videos)
                        if (!string.IsNullOrEmpty(v.Url) && !IsExcludedFromPowerHour(v) && seenUrls.Add(v.Url)) pool.Add(v);
            if (pool.Count == 0)
            {
                foreach (var v in musicTracks)
                    if (!string.IsNullOrEmpty(v.Url) && !IsExcludedFromPowerHour(v) && seenUrls.Add(v.Url)) pool.Add(v);
            }
            if (pool.Count == 0) return;

            var bag = new List<Video>();
            string prevUrl = null;
            for (int r = 0; r < PowerHourTotalClips; r++)
            {
                if (bag.Count == 0)
                {
                    bag.AddRange(pool);
                    for (int i = bag.Count - 1; i > 0; i--)
                    {
                        int j = powerRng.Next(i + 1);
                        var tmp = bag[i];
                        bag[i] = bag[j];
                        bag[j] = tmp;
                    }
                    if (bag.Count > 1 && bag[0].Url == prevUrl)
                    {
                        var swap = bag[0];
                        bag[0] = bag[bag.Count - 1];
                        bag[bag.Count - 1] = swap;
                    }
                }

                var src = bag[0];
                bag.RemoveAt(0);
                prevUrl = src.Url;

                double durSec = ParseDurationSeconds(src.Duration);
                double startOffset = 0;
                if (durSec > PowerHourChunkSeconds + 15)
                {
                    int maxStart = Math.Max(1, (int)(durSec - PowerHourChunkSeconds - 5));
                    startOffset = powerRng.Next(0, maxStart);
                }

                powerHourClips.Add(new Video
                {
                    Id = src.Id,
                    Title = src.Title,
                    Host = src.Host,
                    Description = src.Description,
                    Duration = "1:00",
                    Url = src.Url,
                    Thumbnail = src.Thumbnail,
                    Category = "power-hour",
                    Tags = src.Tags != null ? new List<string>(src.Tags) : new List<string>(),
                    PowerRound = r + 1,
                    ClipStartSeconds = startOffset
                });
            }
            powerHourIndex = 0;
        }

        private int preloadedPowerIndex = -1;
        private double pendingSeekSecondsB = 0;
        private readonly DispatcherTimer powerMinuteBumperTimer = new DispatcherTimer();
        private int minuteBumperTick = 0;
        private bool isMinuteBumperPlaying = false;

        private void ShowPowerMinuteBumper()
        {
            if (PowerMinuteBumper == null) return;
            isMinuteBumperPlaying = true;
            var activeMedia = isPlayerBActive ? mediaB : media;
            try { activeMedia.Pause(); } catch { }

            if (PowerMinuteBumperScale != null)
            {
                PowerMinuteBumperScale.ScaleX = 0.1;
                PowerMinuteBumperScale.ScaleY = 0.1;
            }
            PowerMinuteBumper.Opacity = 1;
            PowerMinuteBumper.Visibility = Visibility.Visible;
            minuteBumperTick = 0;
            // 150 ticks * 50ms = 7.5 seconds fast-paced POV flight into the Ahoy logo
            powerMinuteBumperTimer.Interval = TimeSpan.FromMilliseconds(50);
            powerMinuteBumperTimer.Tick -= PowerMinuteBumperTimer_Tick;
            powerMinuteBumperTimer.Tick += PowerMinuteBumperTimer_Tick;
            powerMinuteBumperTimer.Start();
            try { ElementSoundPlayer.Play(ElementSoundKind.Invoke); } catch { }
        }

        private void PowerMinuteBumperTimer_Tick(object sender, object e)
        {
            minuteBumperTick++;
            double p = Math.Min(1.0, minuteBumperTick / 150.0);

            if (PowerPovRing1Scale != null)
            {
                double r1 = 0.25 + ((minuteBumperTick * 0.09) % 2.4);
                PowerPovRing1Scale.ScaleX = r1;
                PowerPovRing1Scale.ScaleY = r1;
            }
            if (PowerPovRing2Scale != null)
            {
                double r2 = 0.25 + (((minuteBumperTick + 14) * 0.09) % 2.4);
                PowerPovRing2Scale.ScaleX = r2;
                PowerPovRing2Scale.ScaleY = r2;
            }

            if (PowerMinuteBumperScale != null)
            {
                double s;
                if (p < 0.16)
                {
                    double t = p / 0.16;
                    s = 0.1 + (1.0 - Math.Pow(1.0 - t, 3)) * 0.85;
                }
                else if (p < 0.74)
                {
                    double t = (p - 0.16) / 0.58;
                    s = 0.95 + t * 0.45 + Math.Sin(minuteBumperTick * 0.35) * 0.03;
                }
                else
                {
                    double t = (p - 0.74) / 0.26;
                    s = 1.40 + Math.Pow(t, 3.0) * 18.0;
                }
                PowerMinuteBumperScale.ScaleX = s;
                PowerMinuteBumperScale.ScaleY = s;
            }
            if (minuteBumperTick >= 140 && PowerMinuteBumper != null)
            {
                PowerMinuteBumper.Opacity = Math.Max(0, 1.0 - (minuteBumperTick - 140) / 10.0);
            }
            if (minuteBumperTick >= 150)
            {
                HidePowerMinuteBumper();
                if (currentSection == AppSection.PowerHour)
                {
                    var activeMedia = isPlayerBActive ? mediaB : media;
                    try { activeMedia.Play(); } catch { }
                }
            }
        }

        private void HidePowerMinuteBumper()
        {
            powerMinuteBumperTimer.Stop();
            isMinuteBumperPlaying = false;
            if (PowerMinuteBumper != null)
            {
                PowerMinuteBumper.Visibility = Visibility.Collapsed;
                PowerMinuteBumper.Opacity = 1;
            }
        }

        private void PreloadStandbyPowerClip(int nextIndex)
        {
            if (nextIndex < 0 || nextIndex >= powerHourClips.Count || preloadedPowerIndex == nextIndex) return;
            var nextClip = powerHourClips[nextIndex];
            var standby = isPlayerBActive ? media : mediaB;
            try
            {
                preloadedPowerIndex = nextIndex;
                if (isPlayerBActive) pendingSeekSeconds = nextClip.ClipStartSeconds;
                else pendingSeekSecondsB = nextClip.ClipStartSeconds;
                standby.AutoPlay = false;
                standby.Source = MediaSource.CreateFromUri(new Uri(nextClip.Url));
            }
            catch { }
        }

        private void StartPowerHourRound(int index)
        {
            if (powerHourClips.Count == 0) return;
            powerHourIndex = Math.Max(0, Math.Min(powerHourClips.Count - 1, index));
            powerHourRemainingSeconds = PowerHourChunkSeconds;
            var clip = powerHourClips[powerHourIndex];
            PowerClipTitle.Text = clip.Title;
            UpdatePowerClipStatus();

            if (Programs.Visibility == Visibility.Visible)
            {
                Programs.SelectedIndex = powerHourIndex;
            }

            // Seamless YouTube-style continuous video cut if next clip is pre-buffered on standby player
            if (preloadedPowerIndex == powerHourIndex && PlayerB != null)
            {
                var outgoing = isPlayerBActive ? mediaB : media;
                var incoming = isPlayerBActive ? media : mediaB;
                isPlayerBActive = !isPlayerBActive;
                preloadedPowerIndex = -1;

                currentPlayingVideo = clip;
                NowPlaying.Text = clip.Title;
                HeaderChannel.Text = "POWER HOUR";
                HeaderNowPlaying.Text = $"{clip.Title} • {clip.Host}";
                Status.Text = "Continuous Power Hour stream";
                UpdateSaveStatus(clip.Id);

                try
                {
                    if (isPlayerBActive)
                    {
                        PlayerB.Opacity = 1;
                        Player.Opacity = 0;
                    }
                    else
                    {
                        Player.Opacity = 1;
                        PlayerB.Opacity = 0;
                    }
                    outgoing.Pause();
                    incoming.AutoPlay = true;
                    incoming.Play();
                }
                catch { }
            }
            else
            {
                if (isPlayerBActive) mediaB.Pause();
                isPlayerBActive = false;
                preloadedPowerIndex = -1;
                if (PlayerB != null) PlayerB.Opacity = 0;
                if (Player != null) Player.Opacity = 1;
                media.AutoPlay = true;
                PlayVideo(clip, clip.ClipStartSeconds);
            }

            // Collapse guide chrome so Power Hour plays like a pure YouTube full-screen continuous video
            if (GuideDock != null)
            {
                GuideDock.Visibility = Visibility.Collapsed;
            }
            ShowPowerMinuteBumper();
            powerHourTimer.Start();
        }

        private void PowerHourTimer_Tick(object sender, object e)
        {
            if (currentSection != AppSection.PowerHour || isMinuteBumperPlaying || isPowerShuffleAnimating || isPowerFinaleOpen || powerHourClips.Count == 0)
                return;

            var activeMedia = isPlayerBActive ? mediaB : media;
            if (activeMedia.PlaybackSession.PlaybackState != MediaPlaybackState.Playing)
                return;

            powerHourRemainingSeconds--;
            UpdatePowerClipStatus();
            if (powerHourRemainingSeconds == 8 && powerHourIndex + 1 < powerHourClips.Count)
            {
                PreloadStandbyPowerClip(powerHourIndex + 1);
            }

            if (powerHourRemainingSeconds <= 0)
            {
                AdvancePowerHourClip();
            }
        }

        private void UpdatePowerClipStatus()
        {
            PowerClipStatus.Text = $"CLIP {powerHourIndex + 1:D2} / {powerHourClips.Count:D2} · {FormatClock(powerHourRemainingSeconds)} LEFT";
        }

        private void AdvancePowerHourClip()
        {
            if (powerHourClips.Count == 0 || isPowerShuffleAnimating || isPowerFinaleOpen) return;
            HidePowerMinuteBumper();
            powerHourTimer.Stop();

            if (powerHourIndex + 1 >= powerHourClips.Count)
            {
                // End of all 60 1-minute clips: fire the full kinetic Power Shuffle celebration!
                (isPlayerBActive ? mediaB : media).Pause();
                TriggerPowerShuffleAnimation(true, 0);
            }
            else
            {
                // Continuous YouTube-style cut straight into the next 1-minute clip!
                try { ElementSoundPlayer.Play(ElementSoundKind.Focus); } catch { }
                StartPowerHourRound(powerHourIndex + 1);
            }
        }

        private void SetCardArtwork(Image imgControl, string thumbUrl)
        {
            if (imgControl == null || string.IsNullOrEmpty(thumbUrl)) return;
            try { imgControl.Source = new Windows.UI.Xaml.Media.Imaging.BitmapImage(new Uri(thumbUrl)); }
            catch { }
        }

        private void TriggerPowerShuffleAnimation(bool isFinale, int nextIndex)
        {
            if (PowerShuffleOverlay == null || powerHourClips.Count == 0)
            {
                if (!isFinale) StartPowerHourRound(nextIndex);
                return;
            }

            restoreFullWindowAfterShuffle = Player != null && Player.IsFullWindow;
            if (restoreFullWindowAfterShuffle)
            {
                Player.IsFullWindow = false;
            }

            isPowerShuffleAnimating = !isFinale;
            isPowerFinaleOpen = isFinale;
            pendingNextPowerIndex = nextIndex;
            shuffleAnimTick = 0;

            try { ElementSoundPlayer.Play(ElementSoundKind.Invoke); } catch { }

            if (PowerShuffleEyebrow != null)
                PowerShuffleEyebrow.Text = isFinale
                    ? "60 / 60 CLIPS COMPLETE · FULL POWER HOUR CONQUERED!"
                    : $"MINUTE {powerHourIndex + 1:D2} COMPLETE · SHUFFLING DECK";
            if (PowerShuffleHeadline != null)
                PowerShuffleHeadline.Text = isFinale ? "POWER HOUR!" : "POWER SHUFFLE!";
            if (PowerShuffleSubline != null)
                PowerShuffleSubline.Text = isFinale
                    ? "60 random 1-minute cuts shuffled back-to-back! Ready to deal a fresh 60?"
                    : $"Riffling the Ahoy vault for Clip #{nextIndex + 1:D2} of {PowerHourTotalClips}...";
            if (PowerFinaleActions != null)
                PowerFinaleActions.Visibility = isFinale ? Visibility.Visible : Visibility.Collapsed;
            if (PowerShuffleBar != null)
                PowerShuffleBar.Value = 0;

            PowerShuffleOverlay.Visibility = Visibility.Visible;
            powerShuffleAnimTimer.Start();
        }

        private void PowerShuffleAnimTimer_Tick(object sender, object e)
        {
            if (powerHourClips.Count == 0)
            {
                DismissPowerOverlay();
                return;
            }

            shuffleAnimTick++;
            double phase = shuffleAnimTick * 0.42;

            // Kinetic card-riffle transforms
            if (ShuffleCardLeftTransform != null)
            {
                ShuffleCardLeftTransform.TranslateX = -135 + Math.Sin(phase * 1.7) * 28;
                ShuffleCardLeftTransform.TranslateY = 8 + Math.Cos(phase * 2.1) * 10;
                ShuffleCardLeftTransform.Rotation = -10 + Math.Sin(phase * 1.5) * 6;
            }
            if (ShuffleCardRightTransform != null)
            {
                ShuffleCardRightTransform.TranslateX = 135 + Math.Cos(phase * 1.7) * 28;
                ShuffleCardRightTransform.TranslateY = 8 + Math.Sin(phase * 2.1) * 10;
                ShuffleCardRightTransform.Rotation = 10 + Math.Cos(phase * 1.5) * 6;
            }
            if (ShuffleCardCenterTransform != null)
            {
                double bounce = 1.02 + Math.Abs(Math.Sin(phase * 1.2)) * 0.08;
                ShuffleCardCenterTransform.ScaleX = bounce;
                ShuffleCardCenterTransform.ScaleY = bounce;
                ShuffleCardCenterTransform.Rotation = shuffleAnimTick < 24 ? Math.Sin(phase * 2.4) * 3.5 : 0;
            }
            if (PowerShuffleHeadlineScale != null)
            {
                double hPulse = 1.0 + Math.Abs(Math.Sin(phase * 0.9)) * 0.06;
                PowerShuffleHeadlineScale.ScaleX = hPulse;
                PowerShuffleHeadlineScale.ScaleY = hPulse;
            }

            // Riffle random cards rapidly during first 24 ticks, then lock onto target clip
            var leftClip = powerHourClips[powerRng.Next(powerHourClips.Count)];
            var rightClip = powerHourClips[powerRng.Next(powerHourClips.Count)];
            SetCardArtwork(ShuffleCardLeftImg, leftClip.Thumbnail);
            SetCardArtwork(ShuffleCardRightImg, rightClip.Thumbnail);
            if (ShuffleCardLeftTitle != null) ShuffleCardLeftTitle.Text = leftClip.Title;
            if (ShuffleCardRightTitle != null) ShuffleCardRightTitle.Text = rightClip.Title;

            if (shuffleAnimTick < 22)
            {
                var spinClip = powerHourClips[powerRng.Next(powerHourClips.Count)];
                SetCardArtwork(ShuffleCardCenterImg, spinClip.Thumbnail);
                if (ShuffleCardCenterBadge != null)
                    ShuffleCardCenterBadge.Text = isPowerFinaleOpen ? "SHUFFLING 60/60" : $"SHUFFLING #{powerRng.Next(1, 61):D2}";
                if (ShuffleCardCenterTitle != null) ShuffleCardCenterTitle.Text = spinClip.Title;
                if (ShuffleCardCenterHost != null) ShuffleCardCenterHost.Text = spinClip.Host;
            }
            else
            {
                var target = powerHourClips[Math.Max(0, Math.Min(powerHourClips.Count - 1, pendingNextPowerIndex))];
                SetCardArtwork(ShuffleCardCenterImg, target.Thumbnail);
                if (ShuffleCardCenterBadge != null)
                    ShuffleCardCenterBadge.Text = isPowerFinaleOpen ? "✓ 60 / 60 COMPLETE" : $"LOCKED • CLIP #{pendingNextPowerIndex + 1:D2} / 60";
                if (ShuffleCardCenterTitle != null)
                    ShuffleCardCenterTitle.Text = isPowerFinaleOpen ? "60 Clips Shuffled — Full Hour!" : target.Title;
                if (ShuffleCardCenterHost != null)
                    ShuffleCardCenterHost.Text = isPowerFinaleOpen ? "Press Shuffle to deal 60 fresh cuts" : $"{target.Host} · 1:00 Power Cut";
            }

            if (PowerShuffleBar != null)
            {
                PowerShuffleBar.Value = Math.Min(100, shuffleAnimTick * (100.0 / 38.0));
            }

            if (!isPowerFinaleOpen && shuffleAnimTick >= 38)
            {
                powerShuffleAnimTimer.Stop();
                isPowerShuffleAnimating = false;
                if (PowerShuffleOverlay != null) PowerShuffleOverlay.Visibility = Visibility.Collapsed;
                StartPowerHourRound(pendingNextPowerIndex);
                if (restoreFullWindowAfterShuffle && Player != null)
                {
                    Player.IsFullWindow = true;
                    restoreFullWindowAfterShuffle = false;
                }
            }
            else if (isPowerFinaleOpen && shuffleAnimTick >= 44)
            {
                // Settle finale cards cleanly while keeping overlay open for celebration/reshuffle
                powerShuffleAnimTimer.Stop();
                if (ShuffleCardCenterTransform != null)
                {
                    ShuffleCardCenterTransform.Rotation = 0;
                    ShuffleCardCenterTransform.ScaleX = 1.05;
                    ShuffleCardCenterTransform.ScaleY = 1.05;
                }
                if (PowerShuffleBar != null) PowerShuffleBar.Value = 100;
            }
        }

        private void DismissPowerOverlay()
        {
            powerShuffleAnimTimer.Stop();
            isPowerShuffleAnimating = false;
            isPowerFinaleOpen = false;
            restoreFullWindowAfterShuffle = false;
            if (PowerShuffleOverlay != null)
            {
                PowerShuffleOverlay.Visibility = Visibility.Collapsed;
            }
        }

        private void PlayRadio()
        {
            if (radioTracks.Count == 0) return;
            var total = radioTracks.Sum(video => ParseDurationSeconds(video.Duration));
            var elapsed = (DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() - radioEpochMs) / 1000.0;
            var position = total > 0 ? ((elapsed % total) + total) % total : 0;
            foreach (var video in radioTracks)
            {
                var duration = ParseDurationSeconds(video.Duration);
                if (position < duration)
                {
                    PlayVideo(video, hasRadioManifest ? position : 0);
                    return;
                }
                position -= duration;
            }
        }

        private void PlayVideo(Video video, double seekSeconds = 0)
        {
            if (video == null) return;
            currentPlayingVideo = video;
            NowPlaying.Text = video.Title;

            string secLabel = "AHOY TV";
            switch (currentSection)
            {
                case AppSection.OnDemand:
                    secLabel = "ON DEMAND";
                    break;
                case AppSection.Music:
                    secLabel = "AHOY MUSIC";
                    break;
                case AppSection.Radio:
                    secLabel = "RADIO";
                    break;
                case AppSection.PowerHour:
                    secLabel = $"POWER HOUR · CLIP {powerHourIndex + 1:D2} / {PowerHourTotalClips:D2}";
                    break;
                case AppSection.Library:
                    secLabel = "MY LIST";
                    break;
                default:
                    secLabel = "AHOY TV";
                    break;
            }

            HeaderChannel.Text = secLabel;
            HeaderNowPlaying.Text = $"{video.Title} • {video.Host}";
            Status.Text = $"{video.Title} · {video.Host} · Independent Media";
            UpdateSaveStatus(video.Id);

            try
            {
                if (!string.IsNullOrEmpty(video.Thumbnail))
                {
                    Player.PosterSource = new Windows.UI.Xaml.Media.Imaging.BitmapImage(new Uri(video.Thumbnail));
                }
                pendingSeekSeconds = seekSeconds;
                media.Source = MediaSource.CreateFromUri(new Uri(video.Url));
                media.Play();
                WakeGuide();
            }
            catch (Exception)
            {
                Status.Text = "Stream connecting...";
            }
        }

        private void Programs_GotFocus(object sender, RoutedEventArgs e)
        {
            if (e.OriginalSource is FrameworkElement element && element.DataContext is Video focused)
            {
                focusedShelfVideo = focused;
                NowPlaying.Text = focused.Title;
                HeaderNowPlaying.Text = $"{focused.Title} • {focused.Host}";
                Status.Text = SavedStore.Contains(focused.Id)
                    ? $"{focused.Host} · Press [A] to play or [X] to remove from My List"
                    : $"{focused.Host} · Press [A] to play or [X] to save to My List";
                UpdateSaveStatus(focused.Id);
            }
        }

        private void Programs_SelectionChanged(object sender, SelectionChangedEventArgs e)
        {
            if (Programs.SelectedItem is Video selected)
            {
                focusedShelfVideo = selected;
                UpdateSaveStatus(selected.Id);
            }
        }

        private Video ResolveSaveTarget()
        {
            if (Programs.Visibility == Visibility.Visible)
            {
                if (FocusManager.GetFocusedElement() is FrameworkElement fe && fe.DataContext is Video directFocus)
                    return directFocus;
                if (focusedShelfVideo != null)
                    return focusedShelfVideo;
                if (Programs.SelectedItem is Video sel)
                    return sel;
            }
            if (currentSection == AppSection.Channels && FocusManager.GetFocusedElement() is FrameworkElement chEl && chEl.DataContext is Channel focusedCh && focusedCh.Videos != null && focusedCh.Videos.Count > 0)
            {
                var (idx, _) = GetLiveSyncPosition(focusedCh);
                return focusedCh.Videos[idx];
            }
            if (currentPlayingVideo != null)
                return currentPlayingVideo;
            if (playingChannel != null && playingChannel.Videos.Count > playingIndex)
                return playingChannel.Videos[playingIndex];
            return null;
        }

        private void ToggleSaveCurrent()
        {
            var target = ResolveSaveTarget();
            if (target != null && !string.IsNullOrEmpty(target.Id))
            {
                bool isSaved = SavedStore.Toggle(target.Id);
                RefreshAllSavedBadges();
                UpdateSaveStatus(target.Id);
                Status.Text = isSaved
                    ? $"Saved to My List: '{target.Title}' (view anytime in MY LIST tab)"
                    : $"Removed from My List: '{target.Title}'";
                if (currentSection == AppSection.Library)
                {
                    PopulateLibrarySection(false);
                }
            }
        }

        private void UpdateSaveStatus(string videoId)
        {
            bool isSaved = !string.IsNullOrEmpty(videoId) && SavedStore.Contains(videoId);
            SaveIndicator.Text = isSaved ? "SAVED ✓" : "+ MY LIST";
            if (HeroSaveButtonText != null)
                HeroSaveButtonText.Text = isSaved ? "✓ IN MY LIST" : "+ MY LIST";
            if (HeroSaveButton != null)
            {
                HeroSaveButton.Background = isSaved ? savedBrush : inactiveBrush;
                HeroSaveButton.BorderBrush = isSaved ? savedBorderBrush : tabBorderBrush;
            }
        }

        private async void Ended(MediaPlayer sender, object args)
        {
            await Dispatcher.RunAsync(CoreDispatcherPriority.Normal, () => {
                if (sender != (isPlayerBActive ? mediaB : media)) return;
                if (currentSection == AppSection.Channels)
                {
                    if (playingChannel == null || playingChannel.Videos.Count == 0) return;
                    playingIndex = (playingIndex + 1) % playingChannel.Videos.Count;
                    PlayCurrent(0);
                }
                else if (currentSection == AppSection.OnDemand && onDemandVideos.Count > 0)
                {
                    int nextIdx = (onDemandVideos.IndexOf(currentPlayingVideo) + 1) % onDemandVideos.Count;
                    PlayVideo(onDemandVideos[nextIdx]);
                }
                else if (currentSection == AppSection.Music && musicTracks.Count > 0)
                {
                    int nextIdx = (musicTracks.IndexOf(currentPlayingVideo) + 1) % musicTracks.Count;
                    PlayVideo(musicTracks[nextIdx]);
                }
                else if (currentSection == AppSection.Radio && radioTracks.Count > 0)
                {
                    int nextIdx = (radioTracks.IndexOf(currentPlayingVideo) + 1) % radioTracks.Count;
                    PlayVideo(radioTracks[nextIdx]);
                }
                else if (currentSection == AppSection.PowerHour && powerHourClips.Count > 0)
                {
                    AdvancePowerHourClip();
                }
                else if (currentSection == AppSection.Library && libraryVideos.Count > 0)
                {
                    int nextIdx = (libraryVideos.IndexOf(currentPlayingVideo) + 1) % libraryVideos.Count;
                    PlayVideo(libraryVideos[nextIdx]);
                }
            });
        }

        private async void Failed(MediaPlayer sender, MediaPlayerFailedEventArgs args)
        {
            await Dispatcher.RunAsync(CoreDispatcherPriority.Normal, () => {
                if (sender != (isPlayerBActive ? mediaB : media)) return;
                Status.Text = "Stream reconnecting...";
                if (currentSection == AppSection.Channels && playingChannel != null && playingChannel.Videos.Count > 0)
                {
                    playingIndex = (playingIndex + 1) % playingChannel.Videos.Count;
                    PlayCurrent(0);
                }
                else if (currentSection == AppSection.PowerHour && powerHourClips.Count > 0)
                {
                    AdvancePowerHourClip();
                }
            });
        }

        private void OpenPairingOverlay()
        {
            if (PairingOverlay == null) return;
            PairingOverlay.Visibility = Visibility.Visible;
            if (SavedStore.IsPaired)
            {
                var h = SavedStore.AccountHandle ?? "AHOY ID";
                PairingCodeDisplay.Text = $"@{h.Replace("@", "")}";
                PairingStatusText.Text = $"Connected as @{h.Replace("@", "")} (Synchronized). Press [Y] to unlink or [B] to close.";
                return;
            }
            StartPairingFlow();
        }

        private void ClosePairingOverlay(object sender = null, RoutedEventArgs e = null)
        {
            pairingPollTimer.Stop();
            if (PairingOverlay != null)
            {
                PairingOverlay.Visibility = Visibility.Collapsed;
            }
        }

        private async void StartPairingFlow()
        {
            PairingCodeDisplay.Text = "REQUESTING...";
            PairingStatusText.Text = "Contacting id.ahoy.ooo...";
            try
            {
                using (var client = new Windows.Web.Http.HttpClient())
                {
                    var req = new JsonObject();
                    req.SetNamedValue("client_id", JsonValue.CreateStringValue("app.ahoy.xbox"));
                    var content = new Windows.Web.Http.HttpStringContent(req.Stringify(), Windows.Storage.Streams.UnicodeEncoding.Utf8, "application/json");
                    var resp = await client.PostAsync(new Uri("https://id.ahoy.ooo/api/v1/auth/device/code"), content);
                    if (resp.IsSuccessStatusCode)
                    {
                        var text = await resp.Content.ReadAsStringAsync();
                        var data = JsonObject.Parse(text);
                        currentDeviceCode = data.GetNamedString("device_code", "");
                        var userCode = data.GetNamedString("user_code", "");
                        PairingCodeDisplay.Text = userCode;
                        PairingStatusText.Text = "Waiting for authorization on phone or browser...";

                        if (data.ContainsKey("interval") && data.GetNamedValue("interval").ValueType == JsonValueType.Number)
                        {
                            var intervalSec = (int)data.GetNamedNumber("interval");
                            pairingPollTimer.Interval = TimeSpan.FromSeconds(intervalSec > 0 ? intervalSec : 5);
                        }
                        else
                        {
                            pairingPollTimer.Interval = TimeSpan.FromSeconds(5);
                        }
                        pairingPollTimer.Start();
                    }
                    else
                    {
                        PairingCodeDisplay.Text = "ERROR";
                        PairingStatusText.Text = "Could not reach id.ahoy.ooo. Press [B] to close.";
                    }
                }
            }
            catch
            {
                PairingCodeDisplay.Text = "OFFLINE";
                PairingStatusText.Text = "Check network connection. Press [B] to close.";
            }
        }

        private async void PollPairingStatus(object sender, object e)
        {
            if (string.IsNullOrEmpty(currentDeviceCode)) return;
            try
            {
                using (var client = new Windows.Web.Http.HttpClient())
                {
                    var req = new JsonObject();
                    req.SetNamedValue("client_id", JsonValue.CreateStringValue("app.ahoy.xbox"));
                    req.SetNamedValue("device_code", JsonValue.CreateStringValue(currentDeviceCode));
                    var content = new Windows.Web.Http.HttpStringContent(req.Stringify(), Windows.Storage.Streams.UnicodeEncoding.Utf8, "application/json");
                    var resp = await client.PostAsync(new Uri("https://id.ahoy.ooo/api/v1/auth/device/token"), content);
                    var text = await resp.Content.ReadAsStringAsync();
                    var data = JsonObject.Parse(text);

                    if (resp.IsSuccessStatusCode && data.ContainsKey("access_token"))
                    {
                        pairingPollTimer.Stop();
                        var token = data.GetNamedString("access_token");
                        SavedStore.AccessToken = token;

                        string handle = null;
                        if (data.ContainsKey("handle") && data.GetNamedValue("handle").ValueType == JsonValueType.String)
                            handle = data.GetNamedString("handle");
                        else if (data.ContainsKey("account") && data.GetNamedValue("account").ValueType == JsonValueType.Object)
                        {
                            var acct = data.GetNamedObject("account");
                            if (acct.ContainsKey("handle") && acct.GetNamedValue("handle").ValueType == JsonValueType.String)
                                handle = acct.GetNamedString("handle");
                            else if (acct.ContainsKey("displayName") && acct.GetNamedValue("displayName").ValueType == JsonValueType.String)
                                handle = acct.GetNamedString("displayName");
                            else if (acct.ContainsKey("username") && acct.GetNamedValue("username").ValueType == JsonValueType.String)
                                handle = acct.GetNamedString("username");
                            else if (acct.ContainsKey("ahoyId"))
                                handle = acct.GetNamedString("ahoyId");
                        }
                        else if (data.ContainsKey("user") && data.GetNamedValue("user").ValueType == JsonValueType.Object)
                        {
                            var u = data.GetNamedObject("user");
                            if (u.ContainsKey("handle") && u.GetNamedValue("handle").ValueType == JsonValueType.String)
                                handle = u.GetNamedString("handle");
                            else if (u.ContainsKey("username") && u.GetNamedValue("username").ValueType == JsonValueType.String)
                                handle = u.GetNamedString("username");
                        }
                        SavedStore.AccountHandle = handle;
                        UpdateAccountIndicator();

                        PairingStatusText.Text = $"Paired successfully with {handle ?? "AHOY ID"}!";
                        await SavedStore.SyncLibraryAsync(true);
                        RefreshAllSavedBadges();
                        if (currentSection == AppSection.Library) PopulateLibrarySection(false);

                        var closeTimer = new DispatcherTimer { Interval = TimeSpan.FromSeconds(2) };
                        closeTimer.Tick += (s, args) => {
                            closeTimer.Stop();
                            ClosePairingOverlay();
                        };
                        closeTimer.Start();
                    }
                    else if (data.ContainsKey("error"))
                    {
                        var err = data.GetNamedString("error");
                        if (err == "expired_token" || err == "access_denied")
                        {
                            pairingPollTimer.Stop();
                            PairingStatusText.Text = "Code expired or denied. Reopen [Y] to retry.";
                        }
                    }
                }
            }
            catch { }
        }

        private void UpdateAccountIndicator()
        {
            if (AccountIndicator == null) return;
            if (SavedStore.IsPaired)
            {
                var h = SavedStore.AccountHandle;
                AccountIndicator.Text = !string.IsNullOrEmpty(h) ? $"@{h.Replace("@", "")}" : "PAIRED";
                AccountIndicator.Foreground = new Windows.UI.Xaml.Media.SolidColorBrush(Windows.UI.Color.FromArgb(255, 52, 199, 89));
                if (AccountKeycapText != null) AccountKeycapText.Text = "✓";
            }
            else
            {
                AccountIndicator.Text = "PAIR ID";
                AccountIndicator.Foreground = new Windows.UI.Xaml.Media.SolidColorBrush(Windows.UI.Color.FromArgb(255, 208, 208, 216));
                if (AccountKeycapText != null) AccountKeycapText.Text = "Y";
            }
        }

        private void Back(object sender, BackRequestedEventArgs e)
        {
            // CRITICAL: NEVER ALLOW e.Handled TO BE FALSE ON XBOX
            // If false, Xbox OS will terminate the application to Dashboard
            e.Handled = true;
            HandleBackNavigation();
        }

        private void Cleanup(object sender, RoutedEventArgs e)
        {
            bumperTimer.Stop();
            if (IsExperimentalSection(currentSection)) ExperimentalView.NavigateToString("");
            Window.Current.CoreWindow.Activated -= WindowActivated;
            HidePowerMinuteBumper();
            oledTimer.Stop();
            powerHourTimer.Stop();
            powerShuffleAnimTimer.Stop();
            SystemNavigationManager.GetForCurrentView().BackRequested -= Back;
            media.MediaOpened -= MediaOpened;
            media.MediaEnded -= Ended;
            media.MediaFailed -= Failed;
            mediaB.MediaOpened -= MediaBOpened;
            mediaB.MediaEnded -= Ended;
            mediaB.MediaFailed -= Failed;
            media.Dispose();
            mediaB.Dispose();
        }
    }
}
