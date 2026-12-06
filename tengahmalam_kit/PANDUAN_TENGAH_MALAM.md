---
name: "tengah-malam-silhouette-video"
description: "Produksi video horor Tengah Malam: animasi siluet hitam slow-motion per scene, sinkron ke MP3 narasi, 9:16 per part + 16:9 full, plus subtitle .srt/burn-in."
---

# Tengah Malam – animasi siluet + subtitle

Gunakan untuk seri horor channel **Tengah Malam** (Yuda). Input biasanya: `README_for_Claude.md`, `seri_NN_<slug>.md` (narasi lengkap + daftar scene dengan waktu mulai-akhir, kalimat narasi, deskripsi visual, gerakan), dan `audio.zip` berisi `<slug>/speechify_partN.mp3`. Jika user melampirkan `tengah_malam_pipeline_*.zip`, unzip dan pakai kodenya (engine.py, figures.py, props.py, sets.py, render.py, subs.py, sheet.py, sNN.py) — jangan menulis ulang dari nol.

## Aturan gaya (wajib)
- Orang, hantu, benda, rumah, pohon: **siluet hitam pekat**. Anatomi jelas (kepala, tubuh, lengan, kaki). Anak = proporsi anak.
- Hantu: tetap hitam; paling banyak mata merah menyala pelan, bentuk tubuh aneh, kabut. Tanpa wajah detail/kulit/bulu. Abaikan deskripsi "kain kafan putih / hantu pucat".
- Latar: langit gradien senja (oranye-merah-ungu di horizon) yang menggelap ke hampir hitam di bawah. Varian: dusk, night, blood, dawn, rain. Interior = dinding gradien diredupkan + jendela/pintu menampilkan langit terang, supaya siluet terbaca.
- Dressing latar creepy (wajib di setiap shot eksterior): tambahkan siluet hitam yang bikin suasana seram di belakang tokoh, misalnya pohon mati/meranggas dengan dahan bengkok seperti jari, beringin besar dengan akar gantung, rumpun bambu, pohon pisang, nisan miring, pagar kayu reyot, rumah kosong/gubuk miring, tiang listrik dengan kabel melengkung, gagak bertengger di dahan, kelelawar kecil di kejauhan, kabut tipis di tanah. Pilih yang cocok dengan lokasi di narasi (desa, kuburan, hutan, sawah, jalan sepi) dan variasikan antar shot.
  - Susun 2–3 lapis kedalaman: lapis jauh sedikit lebih terang/tertutup kabut (warna langit dicampur ~30–50%), lapis dekat hitam pekat; boleh parallax halus mengikuti zoom.
  - Jangan menutupi tokoh utama: dressing di luar zona |x|<0.25 atau di belakang dan lebih rendah dari figur; kepala/tangan tokoh harus tetap berlatar langit terang.
  - Gerak ambient hanya sangat pelan (dahan/daun bergoyang sedikit, kabut bergeser), bukan aksi baru yang mengalihkan dari narasi.
  - 16:9 (`c.half_w > 0.4`): tambah dressing di sisi kiri/kanan (pohon besar di tepi frame sebagai bingkai).
  - Interior: jendela/pintu memperlihatkan siluet pohon atau dahan di luar; di dalam boleh benda seram yang sesuai (kursi goyang, lampu gantung, tirai sobek), tetap hitam.
  - Buat sebagai fungsi reusable di `sets.py`/`props.py` (mis. `dead_tree()`, `banyan()`, `bamboo()`, `gravestones()`, `crows()`, `fog_layer()`) lalu panggil dari draw shot.
- Gerak = PERSIS yang dikatakan narasi pada detik itu, slow-motion, tenang, tanpa aksi tambahan.
- Satu zoom halus satu arah per shot (ease), tidak ping-pong. Scene a/b dengan visual sama digabung jadi satu shot (satu zoom); multi-beat = crossfade/transisi pose di dalam shot.
- Gambar bersih tanpa teks (subtitle hanya sebagai versi terpisah `_SUB` + file .srt/.ass).
- Jika naskah dan catatan visual bertentangan, ikuti narasi.

## Format
- Part: 9:16 1080x1920, 30 fps. Full: 16:9 1920x1080 30 fps, framing native (komposisi melebar, bukan 9:16 ditempel).
- Durasi part = "Durasi video (wajib tepat)" dibulatkan ke frame 30 fps. Fade-out mulai di "Fade out mulai sekitar" (jika = durasi, fade 2.5 dtk terakhir sebagai hold).
- Audio: mux MP3 asli (`-af apad -t <dur>`), jangan potong/regangkan/rekam ulang.
- Output: `out/<slug>/NN_partN_9x16.mp4`, `NN_partN_16x9.mp4`, `NN_FULL_16x9.mp4`, versi `_SUB`, `subs/*.srt|*.ass`, klip per shot `clips_v|w/NNpN_sXX.mp4`.

## Alur kerja
1. Unzip audio ke folder tersendiri. Cek durasi MP3 vs "Durasi audio narasi".
2. Cari jeda kalimat: `ffmpeg -i partN.mp3 -af silencedetect=n=-40dB:d=0.25 -f null -` → pakai waktunya untuk momen aksi (ketukan, menoleh, menunjuk, mata menyala).
3. Tulis `sNN.py`: satu fungsi draw per shot `(c, t)` dengan `t` = waktu part; `PARTS = [dict(n, dur, fade_start, shots=[S(id, t0, t1, fn, 'in'|'out', amt, focus)])]`. Konten utama dalam |x|<0.25 (9:16 melihat x ±0.28); tambahkan dressing untuk `c.half_w > 0.4` (16:9).
4. Preview dulu: `python3 sheet.py sNN v /tmp/a.png P1:s01:3.0 ...` dan `... w ...`. Periksa: siluet terbaca, tidak terpotong, interior tidak terlalu gelap, hantu hitam.
5. Render: `python3 render.py sNN all` (per-shot encode paralel, concat `-c copy`, mux audio, full = concat 4 part 16:9).
6. Subtitle: `python3 subs.py seri_NN.md audio_src/<slug> out/<slug>/subs NN` → cue per kalimat (kalimat panjang dipecah di koma), waktu diambil dari anchor waktu scene di file seri + DP snap ke jeda audio. Cek urutan cue vs jeda. Burn: `ffmpeg -i in.mp4 -vf ass=file.ass -c:v libx264 -crf 18 -preset veryfast -c:a copy out_SUB.mp4`. Gaya: Montserrat bold putih, outline hitam; 9:16 fs 60 MarginV 300; 16:9 fs 50 MarginV 70.
7. Verifikasi durasi dengan ffprobe, cek 1–2 frame tiap file, kirim file ke user.

## Catatan teknis
- Render: OpenCV + numpy (fillPoly LINE_AA shift=4), figur digambar ke mask lalu blur+threshold (soft union) agar siluet halus. ~0.06 dtk/frame.
- Figur: `Person(h, kind, facing, hat=peci|cap|headcloth|scarf, hair=..., sarong=..., hoe=angle)`, pose dict (tor, hunch, head, ua/fa/th/sh B/F), `ik_arm` untuk tangan menyentuh/menunjuk. `pocong()`, `pocong_lying()`, `eyes()`.
- Interior perlu `dim` ≈0.56 agar figur terbaca. Liang kubur = cutaway dengan cahaya merah tua redup.
- Catatan seri: Seri 07 Lintang = anak perempuan. Seri 04 tanpa hook rewrite; 05–10 sudah ada hook di 3 detik pertama.
## Update owner 2 Des 2026 (berlaku untuk produksi baru)
- **Suara latar horor (wajib):** selain bed drone, tiap video diberi ambience + SFX buatan sendiri (bebas royalti), sesuai adegan:
  jangkrik (malam/desa), hujan + kodok (hujan), angin/bambu berderit (hutan, kuburan), petir (kilat), burung hantu, anjing melolong jauh,
  ayam berkokok (subuh/pagi), burung pagi, gamelan/gong sayup (cerita Jawa), kentongan, ketukan, pintu berderit, tepuk tangan.
  Ambience pelan dan kontinu (sekitar -30 dBFS), SFX aksen pas di kata narasinya (maks sekitar -20 dBFS), semua di-duck di bawah suara narasi.
  Momen penting boleh hening total (semua suara berhenti) supaya kagetnya terasa. Dibuat dengan `amb.py <sid>` dari daftar `AMB` di modul cerita.
- **Warna tema bervariasi:** jangan oren terus. Ganti tema antar adegan: biru bulan (`night`/`biru`), hijau hutan (`jade`/`hijau`),
  ungu (`violet`/`ungu`), tosca (`teal`/`tosca`), merah tegang (`blood`/`merah`), krem (`krem`), emas pagi (`gold`), langit siang (`sky`), oren hanya sesekali.
- **Video panjang (16:9, maks 10 menit):** background lebih terang (render dengan `TM_BRIGHT=1`: palet high-key, lapisan jauh lebih terang,
  vignette tipis; siluet depan tetap hitam). Animasi 2D penuh. Narasi pakai Google AI Studio (Gemini TTS) suara **Leda**,
  key di Network secrets host `generativelanguage.googleapis.com` header `x-goog-api-key`.
- **Suara narasi (owner 6 Des):** SEMUA narasi baru (video panjang + Short) pakai Google AI Studio / Gemini TTS suara **Leda** (`tm/tts_g.py`), bukan Speechify senja lagi. Teks polos bahasa sehari-hari (tanpa kata daerah), ekspresi lewat tanda baca: "...", kalimat pendek, kutipan. Kuota gratis 3.8-flash-tts ~10 request/hari, cadangan gemini-3.1-flash-tts-preview.

- **Thumbnail YouTube (owner 2 Des, contoh "JANGAN ..."):** 1280x720, malam berkabut teal/tosca (kadang ungu), bulan purnama, siluet hitam,
  hantu dengan mata menyala (merah/putih), kabut dan kunang-kunang. Teks di tengah: kecil "CERITA TENGAH MALAM" (putih, renggang),
  besar "JANGAN" (kuning, font Bangers, outline hitam tebal), 1-2 baris hook putih (Bangers, outline hitam), lalu pita merah berujung lancip
  berisi lokasi/waktu (putih, Oswald Bold), mis. "TEPI SUNGAI", "WAKTU MAGRIB". Contoh: `thumb_x02.py`.
- Video panjang di-upload manual oleh owner (Buffer tidak bisa pasang thumbnail); kirim zip: video, thumbnail, judul, deskripsi + chapter.
- **Repliz (owner 2 Des):** API `https://api.repliz.com/public` (Basic auth via network secret). Akun: YouTube @t3ngahmalam `6b0fed0b8a21479a80cb2d2b`; sejak 3 Des: TikTok t3ngahmalam `6b10d1568a21479a80d03d4a`, Instagram tengahmalamstudio `6b10acb18a21479a80ce82c6` (selalu cek ulang `GET /account`, ID bisa berubah).
  - **Thumbnail Repliz WAJIB dari Cloudinary**, jangan `images.buffer.com` (Repliz kena 403 -> post gagal "Download failed: 403 Forbidden", 3 Des). Video upload: `.../video/upload/so_0/v<ver>/<id>.jpg`; video fetch: `.../video/fetch/so_0,f_jpg/<url>`. Link video pomf via Cloudinary fetch aman.
  - Repliz upload file langsung (`/storage/file/init` -> PUT -> `/complete`) butuh paket berbayar; storage akun ini 0 GB. Post gagal bisa `PUT /schedule/<id>/retry`. Swagger lengkap di `GET https://api.repliz.com/public/swagger-ui-init.js`.
  - **JANGAN posting file video yang sama ke 2 akun TikTok** (3 Des: video panjang JANGAN DIURAI di t3ngahmalam kena "Unoriginal, low-quality" karena file identik sudah tayang di tengahmalamstudio). Sejak 3 Des TikTok HANYA t3ngahmalam via Repliz; jadwal TikTok tengahmalamstudio di Buffer dihapus (owner).
  - Salinan jadwal IG Buffer -> TikTok Repliz: `scratchpad/rep_copy.py` + `rep_fix.py`.
  POST `/schedule` {accountId, type:'video', title, description, medias:[{type:'video', url, thumbnail:<url jpg>, **customThumbnail: true**}], scheduleAt ISO}.
  WAJIB `customThumbnail: true` kalau ada thumbnail kustom (tanpa itu YouTube pakai frame acak; kejadian 2 Des). Cek balik GET `/schedule/<id>` bahwa customThumbnail true. Setelah status success, hapus file di Cloudinary.

## Short highlight dari video panjang (owner 6 Des 2026)
- Dari 1 video panjang (±10 mnt) dibuat 8–10 Short highlight (owner minta 10–12; saran 8–10 supaya twist tetap disimpan untuk video panjang), 34–40 dtk, pakai narasi yang sudah ada, potong-lompat (hook kalimat paling seram di depan, berhenti di cliffhanger).
- 5 dtk terakhir: kartu besar "CERITA LENGKAPNYA DI YOUTUBE" + tombol play + judul video panjang + "CHANNEL: TENGAH MALAM". Di YouTube Studio pasang "Related video" ke video panjangnya (manual oleh owner).
- Gaya yang dipilih owner: **SILUET + grading horor** (merah darah / teal dingin per segmen, kontras, vignette, grain, flicker, push-in pelan, kilat merah + glitch RGB tiap potongan, judul font Creepster merah dengan glow, heartbeat + rumble + whoosh + gong). Versi karakter berwarna (TM_COLOR=1, colorize.py) sudah dicoba dan DITOLAK (terlihat seperti kartun anak).
- Script: `tm/make_hl_horror.py <sid> <name>` (SPEC potongan di `tm/make_hl.py`, MODES warna per segmen di make_hl_horror). Gambar 16:9 di tengah (crop 1620x1080 -> 1080x760), latar blur. Output `final/shorts/<sid>/<name>_horor.mp4`.
- Jadwal: sebar 2–3 hari, TikTok maks ±5 post/hari (OpenAPI limit).
- **KEPUTUSAN FINAL owner 6 Des (jangan diganti-ganti lagi):** pakai GAYA SILUET PALING AWAL = animasi siluet engine sendiri (seperti video Tengah Malam sebelumnya / video panjang Wayang). TIDAK pakai gambar AI (ChatGPT/Gemini, make_mc.py hanya arsip uji coba), TIDAK pakai karakter berwarna. Short highlight = format sampel pertama (`make_hl.py`: gambar 16:9 di tengah + latar blur, judul atas, kartu "CERITA LENGKAPNYA DI YOUTUBE" di akhir) + suara penutup ElevenLabs bisik->teriak (Dhawa).
- Short final (`tm/make_hl_plain.py`): tanpa subtitle, tanpa border, gambar besar; tulisan KECIL di bawah (Montserrat 34, 2 baris + hati putih) ajakan subscribe yang DIGANTI-GANTI per Short (SUB_LINES: sayang orang tua / percaya pamali / dilarang keluar maghrib / orang tua yang mendoakan / nenek punya cerita / nonton tengah malam). "Tap 2x ..." boleh sesekali (cerita tentang orang tua), jangan tiap video; jangan janji palsu/imbalan.

## ATURAN PATEN TENGAH MALAM (owner 6 Des 2026 — berlaku untuk semua produksi berikutnya, jangan diubah tanpa izin owner)
**Gaya visual**
1. Animasi = GAYA SILUET PALING AWAL (engine sendiri, TM_BRIGHT=1, warna pastel/teal/merah per scene seperti video Wayang). Bukan gambar AI (ChatGPT/Gemini), bukan karakter berwarna, bukan grading horor merah/teal. Jangan diganti-ganti.
**Suara**
2. Narasi: Google AI Studio / Gemini TTS suara **Leda**, bahasa sehari-hari tanpa kata daerah, gaya host storytelling tanpa "wak", hook di 3 detik pertama. Ambience/SFX horor sendiri (amb.py).
3. Suara penutup Short: ElevenLabs suara **Dhawa** (XfCZjUv5sDvo6hkmjV6d, eleven_v4), pola BISIK pertanyaan pancingan -> jeda -> TERIAK "CERITA LENGKAPNYA... DI YOUTUBE TENGAH MALAM!". Kalimat bisikan beda tiap Short, tidak membocorkan twist.
**Video panjang**
4. Durasi 10–12 menit (±8.600–10.300 karakter naskah), 16:9, siluet, subtitle burn-in, upload via Repliz dengan customThumbnail true (thumbnail dari Cloudinary, bukan images.buffer.com).
**Short (dari tiap video panjang)**
5. 12 Short highlight per video panjang (`tm/make_hl_plain.py`), ±35–40 dtk, potong-lompat narasi asli (hook kalimat paling seram di depan, berhenti di cliffhanger, twist utama disimpan untuk video panjang).
6. Frame 0,1 dtk pertama = COVER gaya grid IG owner (`tm/cover_ig.py`): scene siluet atas, panel warna polos bawah (warna per cerita), judul cerita serif krem + garis tipis, angka besar + "BAGIAN n / N" + judul episode. Teks di zona aman grid 3:4.
7. Tampilan Short: gambar besar di tengah + latar blur, judul atas (CERITA TENGAH MALAM + judul Bangers kuning/putih), TANPA subtitle, TANPA border/garis warna, kilat putih + whoosh tiap potongan.
8. Bawah layar: tulisan KECIL ajakan subscribe + hati putih, kalimat DIGANTI-GANTI per Short (rotasi SUB_LINES: sayang orang tua / pamali / dilarang keluar maghrib / orang tua yang mendoakan / nenek punya cerita / nonton tengah malam). "Tap 2x ..." boleh sesekali saja. Tidak boleh imbalan atau janji palsu (aturan spam YouTube).
9. Akhir Short: kartu "CERITA LENGKAPNYA DI YOUTUBE" + tombol play + judul video panjang + "CHANNEL: TENGAH MALAM", muncul saat teriakan CTA (kilat putih, gong + petir). Di YouTube Studio owner memasang "Related video" ke video panjang.
**Posting**
10. Shorts YouTube lewat Repliz, disebar sepanjang hari; TikTok hanya akun t3ngahmalam (Repliz), maks ±5 post/hari, jangan pernah file sama di 2 akun TikTok. Buffer untuk IG/YouTube lama.
11. Cloudinary: hapus file setelah semua jadwal yang memakainya tayang; thumbnail jadwal tetap disimpan sampai tayang.
**Kerja**
12. Tidak pakai notifikasi/pemantau otomatis (owner tidak suka pesan muncul sendiri). Cek status hanya saat owner bertanya ("cek video").
