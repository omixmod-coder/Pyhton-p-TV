# Modern IPTV Player – PyQt6 + VLC

> ⚡ Reklamsız ve tamamen kendi geliştirdiğim Python tabanlı IPTV oynatıcı.

Bu proje, **M3U8 linkleri ve IPTV playlistlerini** oynatmak için geliştirilmiş modern bir IPTV oynatıcıdır.  
Uygulama **tamamen reklamsız**, kullanıcı dostu ve açık kaynaklıdır.

---

## 🔹 Özellikler

- Tam ekran video oynatma (ESC ile çıkış)  
- Slider ile ileri/geri sarma ve duraklat/oynatma  
- Ses kontrolü  
- M3U8 playlistleri kaydetme ve tekrar yükleme  
- Alt kanallar ve kategoriler listeleniyor  
- Modern PyQt6 arayüzü ile kullanım kolaylığı  

---

## 🔹 Mantık ve Çalışma Şekli

1. Kullanıcı M3U8 linkini veya dosyasını ekler.  
2. Uygulama playlisti ayrıştırır ve kanalları **kategori bazlı liste** halinde gösterir.  
3. Seçilen kanal **VLC medya oynatıcı kütüphanesi** ile oynatılır.  
4. Tam ekran modu ayrı bir pencere olarak çalışır ve **ESC tuşu ile çıkılır**.  
5. Slider ve ses kontrolleri ile standart medya kontrol işlevleri sağlanır.  

Bu mantık sayesinde uygulama hem **hafif**, hem **esnek**, hem de **reklamsız** bir deneyim sunar.

---

## 🔹 Kullanım

1. Python 3.10+ yüklü olmalı  
2. Gerekli paketleri yükleyin:

```bash
pip install PyQt6 python-vlc requests
