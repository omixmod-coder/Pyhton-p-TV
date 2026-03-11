import sys, os, json, platform, requests, re
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QListWidget, QLabel,
                             QLineEdit, QSlider)
from PyQt6.QtCore import Qt, QTimer
import vlc

# VLC PATH
if platform.system() == "Windows":
    vlc_folder = r"C:\Program Files\VideoLAN\VLC"
    os.environ["PATH"] = vlc_folder + ";" + os.environ["PATH"]

SAVE_FILE = "iptv_links.json"
if os.path.exists(SAVE_FILE):
    with open(SAVE_FILE, "r", encoding="utf-8") as f:
        saved_links = json.load(f)
else:
    saved_links = {}

# M3U8 parser
def parse_m3u8(content):
    lines = [l.strip() for l in content.splitlines() if l.strip()]
    channels = []
    current_category = "Genel"
    for line in lines:
        if line.startswith("#EXTINF"):
            cat_match = re.search(r'group-title="(.*?)"', line)
            if cat_match: current_category = cat_match.group(1)
            name_match = re.search(r',(.+)', line)
            name = name_match.group(1) if name_match else "Bilinmeyen"
            channels.append({"name": name, "url": "", "category": current_category})
        elif not line.startswith("#") and channels:
            channels[-1]["url"] = line
    return channels

# Tam ekran pencere
class FullScreenWindow(QWidget):
    """Tam ekran video için ayrı pencere"""
    def __init__(self, player, video_frame, exit_callback):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.Window)
        self.showFullScreen()
        self.player = player
        self.video_frame = video_frame
        self.exit_callback = exit_callback
        layout = QVBoxLayout()
        layout.setContentsMargins(0,0,0,0)
        layout.addWidget(video_frame)
        self.setLayout(layout)
        self.set_video_frame()

    def set_video_frame(self):
        if platform.system()=="Windows":
            self.player.set_hwnd(int(self.video_frame.winId()))
        elif platform.system()=="Darwin":
            self.player.set_nsobject(int(self.video_frame.winId()))
        else:
            self.player.set_xwindow(int(self.video_frame.winId()))

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            # ESC tuşuna basıldığında tam ekranı kapat
            self.close()

# Ana IPTV player
class IPTVPlayer(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Modern IPTV Player")
        self.setGeometry(100,100,1100,600)
        self.channels = []
        self.vlc_instance = vlc.Instance()
        self.player = self.vlc_instance.media_player_new()
        self.fullscreen_window = None

        self.init_ui()
        self.load_saved_links()

        self.timer = QTimer()
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.update_slider)
        self.timer.start()

    def init_ui(self):
        layout = QHBoxLayout(self)

        # Sidebar
        sidebar = QVBoxLayout()
        self.url_input = QLineEdit(); self.url_input.setPlaceholderText("M3U8 URL")
        self.name_input = QLineEdit(); self.name_input.setPlaceholderText("Playlist Adı")
        add_btn = QPushButton("Kaydet ve Yükle"); add_btn.clicked.connect(self.add_link)
        self.channel_list = QListWidget(); self.channel_list.itemClicked.connect(self.play_channel)
        sidebar.addWidget(QLabel("<b>M3U8 Link / Playlist Adı</b>"))
        sidebar.addWidget(self.url_input); sidebar.addWidget(self.name_input); sidebar.addWidget(add_btn)
        sidebar.addWidget(QLabel("<b>Kanal Listesi</b>")); sidebar.addWidget(self.channel_list)

        # Video panel
        video_layout = QVBoxLayout()
        self.video_frame = QLabel("Video oynatıcı")
        self.video_frame.setStyleSheet("background-color:black;")
        self.video_frame.setAlignment(Qt.AlignmentFlag.AlignCenter)
        video_layout.addWidget(self.video_frame)

        # Kontrol bar
        control_layout = QHBoxLayout()
        self.play_btn = QPushButton("▶️"); self.play_btn.clicked.connect(self.play_current)
        self.pause_btn = QPushButton("⏸️"); self.pause_btn.clicked.connect(self.pause)
        self.stop_btn = QPushButton("⏹️"); self.stop_btn.clicked.connect(self.stop)
        self.ff_btn = QPushButton("⏩ 10s"); self.ff_btn.clicked.connect(lambda: self.skip(10))
        self.rw_btn = QPushButton("⏪ 10s"); self.rw_btn.clicked.connect(lambda: self.skip(-10))
        self.fullscreen_btn = QPushButton("🔲"); self.fullscreen_btn.clicked.connect(self.toggle_fullscreen)
        self.volume_slider = QSlider(Qt.Orientation.Horizontal); self.volume_slider.setRange(0,100); self.volume_slider.setValue(80); self.volume_slider.valueChanged.connect(self.set_volume)
        self.progress_slider = QSlider(Qt.Orientation.Horizontal); self.progress_slider.setRange(0,1000); self.progress_slider.sliderReleased.connect(self.slider_released)

        control_layout.addWidget(self.rw_btn); control_layout.addWidget(self.play_btn); control_layout.addWidget(self.pause_btn); control_layout.addWidget(self.stop_btn)
        control_layout.addWidget(self.ff_btn); control_layout.addWidget(self.fullscreen_btn)
        control_layout.addWidget(QLabel("Ses")); control_layout.addWidget(self.volume_slider)

        video_layout.addWidget(self.progress_slider)
        video_layout.addLayout(control_layout)

        layout.addLayout(sidebar,2)
        layout.addLayout(video_layout,5)

    # Playlist işlemleri
    def add_link(self):
        url = self.url_input.text().strip(); name = self.name_input.text().strip()
        if not url or not name: return
        saved_links[name] = url; self.save_links(); self.load_playlist(url)
        self.url_input.clear(); self.name_input.clear()

    def save_links(self):
        with open(SAVE_FILE,"w",encoding="utf-8") as f: json.dump(saved_links,f,indent=4)

    def load_saved_links(self):
        self.channel_list.clear(); self.channels=[]
        for playlist_name,url in saved_links.items():
            self.channel_list.addItem(f"--- {playlist_name} ---"); self.load_playlist(url)

    def load_playlist(self,url):
        try:
            if url.startswith("http"): r = requests.get(url); content = r.text
            else: content = open(url,"r",encoding="utf-8").read()
            channels = parse_m3u8(content)
            self.channels.extend(channels)
            for ch in channels: self.channel_list.addItem(f"{ch['name']} ({ch['category']})")
        except Exception as e: print("Playlist yüklenemedi:", e)

    # Video kontrolleri
    def play_channel(self,item):
        name = item.text()
        if name.startswith("---"): return
        for ch in self.channels:
            display_name = f"{ch['name']} ({ch['category']})"
            if display_name==name: url=ch["url"]; break
        else: return
        media = self.vlc_instance.media_new(url); self.player.set_media(media)
        self.set_video_frame()
        self.player.play()

    def set_video_frame(self):
        if platform.system()=="Windows": self.player.set_hwnd(int(self.video_frame.winId()))
        elif platform.system()=="Darwin": self.player.set_nsobject(int(self.video_frame.winId()))
        else: self.player.set_xwindow(int(self.video_frame.winId()))

    def play_current(self): self.player.play()
    def pause(self): self.player.pause()
    def stop(self): self.player.stop()
    def skip(self,seconds): t=self.player.get_time()+(seconds*1000); self.player.set_time(max(t,0))
    def set_volume(self,value): self.player.audio_set_volume(value)

    # Tam ekran (ayrı pencere)
    def toggle_fullscreen(self):
        if self.fullscreen_window is None:
            self.fullscreen_window = FullScreenWindow(self.player, self.video_frame, self.exit_fullscreen)
            self.fullscreen_window.show()
            self.fullscreen_window.closeEvent = self.exit_fullscreen
        else:
            self.fullscreen_window.close()

    def exit_fullscreen(self,event):
        # Video frame’i ana pencereye geri bağla
        self.video_frame.setParent(None)
        self.layout().itemAt(1).layout().insertWidget(0,self.video_frame)
        self.set_video_frame()
        self.fullscreen_window = None
        event.accept()

    # Slider
    def update_slider(self):
        if self.player.is_playing():
            length = self.player.get_length()
            if length>0:
                val = int(self.player.get_time()*1000/length)
                self.progress_slider.blockSignals(True)
                self.progress_slider.setValue(val)
                self.progress_slider.blockSignals(False)

    def slider_released(self):
        val = self.progress_slider.value()
        length = self.player.get_length()
        if length>0:
            t = int(val*length/1000)
            self.player.set_time(t)

if __name__=="__main__":
    app = QApplication(sys.argv)
    window = IPTVPlayer()
    window.show()
    sys.exit(app.exec())
