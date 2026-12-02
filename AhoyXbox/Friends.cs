using System;
using System.Threading.Tasks;
using Windows.Data.Json;
using Windows.Storage.Streams;
using Windows.UI.Xaml.Media;
using Windows.UI.Xaml.Media.Imaging;
using Windows.UI.Xaml;
using Windows.UI.Xaml.Controls;
using Windows.Web.Http;
using Windows.Web.Http.Headers;

namespace AhoyXbox
{
    public sealed partial class MainPage
    {
        private ContentDialog friendsDialog;

        private void OpenFriends_Click(object sender, RoutedEventArgs args)
        {
            ShowFriends(null);
        }

        private void SendToFriend_Click(object sender, RoutedEventArgs args)
        {
            var video = ResolveSaveTarget();
            if (video != null && !string.IsNullOrEmpty(video.Id)) ShowFriends(video);
        }

        private async void ShowFriends(Video recommendation, bool completedPowerHour = false)
        {
            if (friendsDialog != null) return;
            if (!SavedStore.IsPaired)
            {
                OpenPairingOverlay();
                PairingStatusText.Text = "Pair your AHOY ID to use Friends.";
                return;
            }

            ClosePairingOverlay();
            if (Player.IsFullWindow) Player.IsFullWindow = false;
            var status = new TextBlock { Text = "Loading friends…", TextWrapping = TextWrapping.Wrap };
            var rows = new StackPanel { Spacing = 10 };
            var body = new StackPanel { Spacing = 12 };
            if (recommendation != null)
                body.Children.Add(new TextBlock { Text = recommendation.Title, TextWrapping = TextWrapping.Wrap });
            body.Children.Add(status);
            body.Children.Add(new ScrollViewer { Content = rows, MaxHeight = 380 });
            var dialog = new ContentDialog
            {
                Title = recommendation == null ? "Friends" : "Send to a friend",
                CloseButtonText = "Close",
                Content = body
            };
            friendsDialog = dialog;
            Video playAfterClose = null;

            try
            {
                var opened = dialog.ShowAsync();
                await LoadFriendRowsAsync(rows, status, recommendation, completedPowerHour, video =>
                {
                    playAfterClose = video;
                    dialog.Hide();
                });
                await opened;
            }
            finally
            {
                friendsDialog = null;
            }

            if (playAfterClose != null)
            {
                var section = musicTracks.Exists(track => track.Id == playAfterClose.Id)
                    ? AppSection.Music
                    : radioTracks.Exists(track => track.Id == playAfterClose.Id) ? AppSection.Radio : AppSection.OnDemand;
                SetSection(section);
                PlayVideo(playAfterClose);
            }
        }

        private void SharePowerHourActivity_Click(object sender, RoutedEventArgs args)
        {
            ShowFriends(null, true);
        }

        private async Task LoadFriendRowsAsync(StackPanel rows, TextBlock status, Video recommendation, bool completedPowerHour, Action<Video> play)
        {
            if (completedPowerHour || recommendation != null)
            {
                var kind = completedPowerHour ? "power-hour"
                    : musicTracks.Exists(track => track.Id == recommendation.Id) || radioTracks.Exists(track => track.Id == recommendation.Id)
                        ? "listened" : "watched";
                var item = completedPowerHour ? "power-hour" : recommendation.Id;
                var title = completedPowerHour ? "Power Hour" : recommendation.Title;
                rows.Children.Add(FriendAction("Share with all friends", status, async () =>
                {
                    var post = FriendPayload("post", null, item);
                    post["kind"] = JsonValue.CreateStringValue(kind);
                    post["title"] = JsonValue.CreateStringValue(title.Substring(0, Math.Min(title.Length, 160)));
                    await FriendsRequestAsync(post, "/activity");
                    return "Shared with your friends.";
                }));
                if (completedPowerHour)
                {
                    status.Text = "Share your completed Power Hour with accepted friends.";
                    return;
                }
            }

            try
            {
                var model = await FriendsRequestAsync();
                if (recommendation == null) rows.Children.Clear();
                status.Text = recommendation == null
                    ? "Manage requests at id.ahoy.ooo/friends."
                    : "Choose a friend to send this title.";
                if (recommendation != null)
                {
                    foreach (var entry in model.GetNamedArray("friends"))
                    {
                        var friend = entry.GetObject();
                        if (friend.GetNamedString("status") != "friend") continue;
                        var recipient = friend.GetNamedString("ahoyId");
                        rows.Children.Add(FriendAction(FriendLabel(friend), status, async () =>
                        {
                            await FriendsRequestAsync(FriendPayload("recommend", recipient, recommendation.Id));
                            return "Recommendation sent to " + FriendLabel(friend) + ".";
                        }));
                    }
                    if (rows.Children.Count == 1) status.Text = "Add a friend first at id.ahoy.ooo/friends.";
                    return;
                }

                var activity = new StackPanel { Spacing = 10 };
                var activityButton = new Button { Content = "Friends activity" };
                activityButton.Click += async (sender, args) =>
                {
                    activity.Visibility = activity.Visibility == Visibility.Visible ? Visibility.Collapsed : Visibility.Visible;
                    if (activity.Visibility == Visibility.Visible)
                    {
                        try { await LoadActivityAsync(activity, status, play); }
                        catch { status.Text = "Could not load Friends activity."; }
                    }
                };
                activity.Visibility = Visibility.Collapsed;
                rows.Children.Add(activityButton);
                rows.Children.Add(activity);

                foreach (var entry in model.GetNamedArray("friends"))
                {
                    var friend = entry.GetObject();
                    var state = friend.GetNamedString("status");
                    rows.Children.Add(new TextBlock
                    {
                        Text = FriendLabel(friend) + (state == "incoming" ? " · Request received" : state == "outgoing" ? " · Request sent" : "")
                    });
                }

                rows.Children.Add(new TextBlock { Text = "Recommendations", FontSize = 20 });
                var catalog = LibraryCatalog();
                var inbox = model.GetNamedArray("recommendations");
                if (inbox.Count == 0) rows.Children.Add(new TextBlock { Text = "No recommendations yet." });
                foreach (var entry in inbox)
                {
                    var rec = entry.GetObject();
                    var itemId = rec.GetNamedString("itemId");
                    bool available = catalog.TryGetValue(itemId, out var video);
                    rows.Children.Add(new TextBlock
                    {
                        Text = (available ? video.Title : "Title unavailable") + " · From " + FriendLabel(rec),
                        TextWrapping = TextWrapping.Wrap
                    });
                    if (!available) continue;
                    var actions = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 10 };
                    var playButton = new Button { Content = "Play" };
                    playButton.Click += (s, e) => play(video);
                    actions.Children.Add(playButton);
                    actions.Children.Add(FriendAction("Save to My List", status, async () =>
                    {
                        var result = await FriendsRequestAsync(FriendPayload("save", null, itemId));
                        if (!result.GetNamedBoolean("ok", false)) return "This recommendation is unavailable.";
                        await SyncAndRefreshLibraryAsync();
                        return "Saved to My List.";
                    }));
                    rows.Children.Add(actions);
                }
            }
            catch
            {
                status.Text = "Could not load Friends. Re-pair your AHOY ID or try again.";
            }
        }

        private async Task LoadActivityAsync(StackPanel rows, TextBlock status, Action<Video> play)
        {
            var model = await FriendsRequestAsync(null, "/activity");
            rows.Children.Clear();
            var posts = model.GetNamedArray("posts");
            if (posts.Count == 0) rows.Children.Add(new TextBlock { Text = "No shared activity yet." });
            var catalog = LibraryCatalog();
            foreach (var entry in posts)
            {
                var post = entry.GetObject();
                var kind = post.GetNamedString("kind");
                var verb = kind == "listened" ? "listened to" : kind == "power-hour" ? "finished" : "watched";
                var card = new StackPanel { Spacing = 6, Margin = new Thickness(0, 0, 0, 12) };
                card.Children.Add(new TextBlock
                {
                    Text = $"{FriendLabel(post)} {verb} {post.GetNamedString("title")}",
                    TextWrapping = TextWrapping.Wrap,
                    FontSize = 18
                });
                if (DateTimeOffset.TryParse(post.GetNamedString("createdAt"), out var date))
                    card.Children.Add(new TextBlock { Text = date.ToLocalTime().ToString("f"), Opacity = 0.75 });
                var photo = post.GetNamedString("photo", "");
                const string jpegPrefix = "data:image/jpeg;base64,";
                if (photo.StartsWith(jpegPrefix, StringComparison.Ordinal))
                {
                    try
                    {
                        using (var stream = new InMemoryRandomAccessStream())
                        {
                            using (var writer = new DataWriter(stream))
                            {
                                writer.WriteBytes(Convert.FromBase64String(photo.Substring(jpegPrefix.Length)));
                                await writer.StoreAsync();
                                writer.DetachStream();
                            }
                            stream.Seek(0);
                            var bitmap = new BitmapImage { DecodePixelWidth = 320 };
                            await bitmap.SetSourceAsync(stream);
                            card.Children.Add(new Image { Source = bitmap, MaxWidth = 300, MaxHeight = 150, Stretch = Stretch.Uniform, HorizontalAlignment = HorizontalAlignment.Left });
                        }
                    }
                    catch { }
                }

                var actions = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 10 };
                if (catalog.TryGetValue(post.GetNamedString("itemId"), out var video))
                {
                    var playButton = new Button { Content = "Play" };
                    playButton.Click += (sender, args) => play(video);
                    actions.Children.Add(playButton);
                    actions.Children.Add(FriendAction("Save to My List", status, async () =>
                    {
                        var save = new JsonObject
                        {
                            ["action"] = JsonValue.CreateStringValue("save"),
                            ["id"] = JsonValue.CreateStringValue(post.GetNamedString("id"))
                        };
                        await FriendsRequestAsync(save, "/activity");
                        await SyncAndRefreshLibraryAsync();
                        return "Saved to My List.";
                    }));
                }
                var mine = post.GetNamedNumber("mine") == 1;
                var liked = post.GetNamedNumber("liked") == 1;
                var count = post.GetNamedNumber("kudos");
                var id = post.GetNamedString("id");
                if (mine) actions.Children.Add(new TextBlock { Text = $"{count} kudos", VerticalAlignment = VerticalAlignment.Center });
                actions.Children.Add(FriendAction(mine ? "Remove post" : $"{(liked ? "Undo kudos" : "Kudos")} · {count}", status, async () =>
                {
                    var action = mine ? "delete" : liked ? "undo-kudos" : "kudos";
                    var payload = new JsonObject { ["action"] = JsonValue.CreateStringValue(action), ["id"] = JsonValue.CreateStringValue(id) };
                    await FriendsRequestAsync(payload, "/activity");
                    await LoadActivityAsync(rows, status, play);
                    return mine ? "Post removed." : "Kudos updated.";
                }));
                card.Children.Add(actions);
                rows.Children.Add(card);
            }
        }

        private static string FriendLabel(JsonObject account)
        {
            return account.TryGetValue("handle", out var handle) && handle.ValueType == JsonValueType.String
                ? "@" + handle.GetString()
                : account.GetNamedString("ahoyId");
        }

        private static Button FriendAction(string label, TextBlock status, Func<Task<string>> action)
        {
            var button = new Button { Content = label };
            button.Click += async (s, e) =>
            {
                button.IsEnabled = false;
                try { status.Text = await action(); }
                catch { status.Text = "Could not complete that action. Try again."; }
                finally { button.IsEnabled = true; }
            };
            return button;
        }

        private static JsonObject FriendPayload(string action, string recipient, string item)
        {
            var payload = new JsonObject { ["action"] = JsonValue.CreateStringValue(action) };
            if (recipient != null) payload["ahoyId"] = JsonValue.CreateStringValue(recipient);
            payload["itemId"] = JsonValue.CreateStringValue(item);
            return payload;
        }

        private static async Task<JsonObject> FriendsRequestAsync(JsonObject payload = null, string path = "")
        {
            using (var client = new HttpClient())
            {
                client.DefaultRequestHeaders.Authorization = new HttpCredentialsHeaderValue("Bearer", SavedStore.AccessToken);
                var endpoint = new Uri("https://id.ahoy.ooo/api/v1/me/friends" + path);
                using (var response = payload == null
                    ? await client.GetAsync(endpoint)
                    : await client.PostAsync(endpoint, new HttpStringContent(payload.Stringify(), Windows.Storage.Streams.UnicodeEncoding.Utf8, "application/json")))
                {
                    response.EnsureSuccessStatusCode();
                    return JsonObject.Parse(await response.Content.ReadAsStringAsync());
                }
            }
        }
    }
}
