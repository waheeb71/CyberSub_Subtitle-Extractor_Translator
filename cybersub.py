import sys
import os
import subprocess
import json
from pathlib import Path
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QLineEdit, 
                             QFileDialog, QComboBox, QProgressBar, QTextEdit,
                             QGroupBox, QRadioButton, QButtonGroup, QMessageBox,
                             QCheckBox, QSplashScreen)
from PyQt5.QtCore import QThread, pyqtSignal, Qt, QTimer
from PyQt5.QtGui import QFont, QIcon, QPixmap, QPainter, QColor
import whisper
from datetime import timedelta
import torch
from datetime import datetime

if getattr(sys, 'frozen', False):
    app_root = Path(sys._MEIPASS)
else:
    app_root = Path(__file__).parent

whisper_res_dir = app_root / "whisper" / "assets"
bin_folder = Path(__file__).parent / "bin"
if bin_folder.exists():
    ffmpeg_exec = bin_folder / "ffmpeg.exe"
else:
    ffmpeg_exec = Path(sys._MEIPASS) / "bin" / "ffmpeg.exe" if getattr(sys, 'frozen', False) else None

if ffmpeg_exec:
    try:
        subprocess.run([str(ffmpeg_exec), '-version'], capture_output=True, check=True, timeout=5)
        print("✅ ffmpeg موجود في:", ffmpeg_exec)
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        print("⚠️ تحذير ffmpeg:", e)
    except Exception as e:
        print("⚠️ خطأ أثناء تشغيل ffmpeg:", e)


class SplashScreen(QSplashScreen):
    def __init__(self):
        img = QPixmap(450, 320)
        img.fill(QColor(45, 52, 54))
        
        p = QPainter(img)
        
        from PyQt5.QtGui import QLinearGradient
        grad = QLinearGradient(0, 0, 0, 320)
        grad.setColorAt(0, QColor(52, 73, 94))
        grad.setColorAt(1, QColor(44, 62, 80))
        p.fillRect(img.rect(), grad)
        
        p.setPen(QColor(255, 255, 255))
        
        h1 = QFont("Arial", 32, QFont.Bold)
        p.setFont(h1)
        p.drawText(img.rect().adjusted(0, 80, 0, 0), Qt.AlignHCenter | Qt.AlignTop, "CyberSub")
        
        h2 = QFont("Arial", 12)
        p.setFont(h2)
        p.setPen(QColor(189, 195, 199))
        p.drawText(img.rect().adjusted(0, 140, 0, 0), Qt.AlignHCenter | Qt.AlignTop, "استخراج وترجمة الترجمات باحترافية")
        
        h3 = QFont("Arial", 11)
        p.setFont(h3)
        p.setPen(QColor(52, 152, 219))
        p.drawText(20, 280, "جارِ التشغيل، يرجى الانتظار...")
        
        p.end()
        super().__init__(img)
        self.setWindowFlags(Qt.SplashScreen | Qt.FramelessWindowHint)

      
    def showMessage(self, msg):
        super().showMessage(msg, Qt.AlignBottom | Qt.AlignCenter, QColor(52, 152, 219))


class SetupThread(QThread):
    progress = pyqtSignal(str)
    finished = pyqtSignal(bool, str)
    
    def run(self):
        try:
            self.progress.emit("جاري التحقق من المتطلبات...")
            
            self.progress.emit("جاري تحميل نموذج Whisper...")
            try:
                whisper.load_model("base")
            except Exception as e:
                self.progress.emit(f"تحذير: {str(e)}")
            
            self.progress.emit("تم التثبيت بنجاح!")
            self.finished.emit(True, "تم إعداد التطبيق بنجاح")
            
        except Exception as e:
            self.finished.emit(False, f"خطأ في التثبيت: {str(e)}")


class TranscriptionThread(QThread):
    progress = pyqtSignal(str)
    progress_percent = pyqtSignal(int)
    finished = pyqtSignal(bool, str, str, str)
    
    def __init__(self, src, dest, fmt, mdl, lng=None):
        super().__init__()
        self.src = src
        self.dest = dest
        self.fmt = fmt
        self.mdl = mdl
        self.lng = lng
    
    def run(self):
        try:
            self.progress.emit(f"جاري تحميل نموذج Whisper ({self.mdl})...")
            self.progress_percent.emit(10)
            
            dev = "cuda" if torch.cuda.is_available() else "cpu"
            m = whisper.load_model(self.mdl, device=dev)
            
            self.progress.emit("✅ تم تحميل النموذج بنجاح")
            self.progress_percent.emit(30)
            
            self.progress.emit("🎵 جاري تحليل الصوت واستخراج الترجمات...")
            self.progress_percent.emit(50)
            
            res = m.transcribe(
                self.src,
                language=self.lng,
                verbose=None
            )
            
            lang_detected = res.get('language', 'unknown')
            self.progress.emit(f"🌐 اللغة المكتشفة: {lang_detected}")
            self.progress_percent.emit(80)
            
            self.progress.emit("💾 جاري حفظ الملف...")
            
            if self.fmt == 'srt':
                self.write_srt(res, self.dest)
            elif self.fmt == 'ass':
                self.write_ass(res, self.dest)
            elif self.fmt == 'txt':
                self.write_txt(res, self.dest)
            
            self.progress_percent.emit(100)
            self.progress.emit("✅ تم الحفظ بنجاح!")
            self.finished.emit(True, f"تم استخراج الترجمات بنجاح!\nاللغة: {lang_detected}", self.dest, lang_detected)
            
        except Exception as e:
            self.progress_percent.emit(0)
            self.finished.emit(False, f"خطأ في الاستخراج: {str(e)}", "", "")
    
    def get_ts(self, sec):
        td = timedelta(seconds=sec)
        h = td.seconds // 3600
        m = (td.seconds % 3600) // 60
        s = td.seconds % 60
        ms = td.microseconds // 1000
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    
    def write_srt(self, res, out):
        with open(out, 'w', encoding='utf-8') as f:
            for idx, seg in enumerate(res['segments'], start=1):
                t1 = self.get_ts(seg['start'])
                t2 = self.get_ts(seg['end'])
                txt = seg['text'].strip()
                
                f.write(f"{idx}\n")
                f.write(f"{t1} --> {t2}\n")
                f.write(f"{txt}\n\n")
    
    def write_ass(self, res, out):
        with open(out, 'w', encoding='utf-8') as f:
            f.write("[Script Info]\n")
            f.write("Title: Whisper Subtitles\n")
            f.write("ScriptType: v4.00+\n")
            f.write("Collisions: Normal\n\n")
            
            f.write("[V4+ Styles]\n")
            f.write("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n")
            f.write("Style: Default,Arial,20,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2,2,2,10,10,10,1\n\n")
            
            f.write("[Events]\n")
            f.write("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
            
            for seg in res['segments']:
                t1 = self.get_ass_ts(seg['start'])
                t2 = self.get_ass_ts(seg['end'])
                txt = seg['text'].strip()
                
                f.write(f"Dialogue: 0,{t1},{t2},Default,,0,0,0,,{txt}\n")
    
    def get_ass_ts(self, sec):
        td = timedelta(seconds=sec)
        h = td.seconds // 3600
        m = (td.seconds % 3600) // 60
        s = td.seconds % 60
        cs = td.microseconds // 10000
        return f"{h:01d}:{m:02d}:{s:02d}.{cs:02d}"
    
    def write_txt(self, res, out):
        with open(out, 'w', encoding='utf-8') as f:
            for seg in res['segments']:
                f.write(seg['text'].strip() + '\n')


class TranslationThread(QThread):
    progress = pyqtSignal(str)
    progress_percent = pyqtSignal(int)
    finished = pyqtSignal(bool, str, str)
    
    def __init__(self, inp, outp, tgt):
        super().__init__()
        self.inp = inp
        self.outp = outp
        self.tgt = tgt
    
    def run(self):
        try:
            from deep_translator import GoogleTranslator
            
            self.progress.emit("📖 جاري قراءة ملف الترجمة...")
            self.progress_percent.emit(10)
            
            with open(self.inp, 'r', encoding='utf-8') as f:
                data = f.read()
            
            chunks = data.strip().split('\n\n')
            trans = GoogleTranslator(source='auto', target=self.tgt)
            
            out_chunks = []
            cnt = len(chunks)
            
            for i, ch in enumerate(chunks, 1):
                pct = int(10 + (i / cnt) * 80)
                self.progress_percent.emit(pct)
                self.progress.emit(f"🌐 جاري الترجمة... {i}/{cnt} ({pct}%)")
                
                lns = ch.split('\n')
                if len(lns) >= 3:
                    num = lns[0]
                    ts = lns[1]
                    txt = '\n'.join(lns[2:])
                    
                    try:
                        txt_trans = trans.translate(txt)
                        new_ch = f"{num}\n{ts}\n{txt_trans}"
                        out_chunks.append(new_ch)
                    except Exception as e:
                        self.progress.emit(f"⚠️ تخطي جزء: {str(e)}")
                        out_chunks.append(ch)
            
            self.progress.emit("💾 جاري حفظ الملف...")
            self.progress_percent.emit(95)
            
            with open(self.outp, 'w', encoding='utf-8') as f:
                f.write('\n\n'.join(out_chunks))
            
            self.progress_percent.emit(100)
            self.progress.emit("✅ تمت الترجمة بنجاح!")
            self.finished.emit(True, f"تمت ترجمة الملف بنجاح إلى: {Path(self.outp).name}", self.outp)
            
        except Exception as e:
            self.progress_percent.emit(0)
            self.finished.emit(False, f"خطأ في الترجمة: {str(e)}", "")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CyberSub - استخراج وترجمة الترجمات")
        self.setGeometry(100, 100, 950, 750)
        self.setWindowFlags(Qt.Window) 
        self.tmr = QTimer()
        self.tmr.timeout.connect(self.refresh_time)
        self.t0 = None

        ico = app_root / "icon.ico"
        if ico.exists():
            self.setWindowIcon(QIcon(str(ico)))
        
        self.setStyleSheet("""
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #f8f9fa, stop:1 #e9ecef);
            }

            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                color: #2c3e50;
                border: 2px solid #3498db;
                border-radius: 10px;
                margin-top: 18px;
                padding-top: 12px;
                background-color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 20px;
                padding: 5px 10px;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #3498db, stop:1 #2980b9);
                border-radius: 5px;
                color: white;
            }

            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #3498db, stop:1 #2980b9);
                color: white;
                border: none;
                padding: 12px 20px;
                border-radius: 8px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2980b9, stop:1 #2573a7);
            }
            QPushButton:pressed {
                background: #1c5a85;
                padding-top: 14px;
                padding-bottom: 10px;
            }
            QPushButton:disabled {
                background: #bdc3c7;
                color: #7f8c8d;
            }

            QLineEdit {
                padding: 10px;
                border: 2px solid #bdc3c7;
                border-radius: 6px;
                font-size: 12px;
                background-color: #ffffff;
                color: #2d3436;
            }
            QLineEdit:focus {
                border-color: #3498db;
                background-color: #f0f8ff;
            }

            QComboBox {
                padding: 8px 12px;
                border: 2px solid #bdc3c7;
                border-radius: 6px;
                background-color: #ffffff;
                color: #2d3436;
                font-size: 12px;
            }
            QComboBox:focus {
                border-color: #3498db;
            }
            QComboBox:hover {
                border-color: #3498db;
                background-color: #f0f8ff;
            }
            QComboBox::drop-down {
                border: none;
                width: 30px;
            }

            QCheckBox {
                font-size: 12px;
                padding: 6px;
                color: #2d3436;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border: 2px solid #bdc3c7;
                border-radius: 4px;
                background-color: #ffffff;
            }
            QCheckBox::indicator:checked {
                background-color: #3498db;
                border-color: #3498db;
                image: url(data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTYiIGhlaWdodD0iMTYiIHZpZXdCb3g9IjAgMCAxNiAxNiIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEzIDRMNiAxMUwzIDgiIHN0cm9rZT0id2hpdGUiIHN0cm9rZS13aWR0aD0iMiIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIi8+Cjwvc3ZnPgo=);
            }
            QCheckBox::indicator:hover {
                border-color: #3498db;
            }

            QProgressBar {
                border: 2px solid #3498db;
                border-radius: 8px;
                background-color: #ecf0f1;
                text-align: center;
                color: #2c3e50;
                font-weight: bold;
                font-size: 13px;
                height: 28px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #3498db, stop:0.5 #2ecc71, stop:1 #3498db);
                border-radius: 6px;
                margin: 2px;
            }

            QTextEdit {
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                background-color: #fdfefe;
                color: #2d3436;
                font-size: 11px;
                padding: 8px;
                font-family: 'Consolas', 'Courier New', monospace;
            }

            QLabel {
                color: #2c3e50;
                font-size: 12px;
            }
        """)
        
        self.setup_ui()
        self.verify_setup()
    
    def setup_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        vb = QVBoxLayout(root)
        vb.setSpacing(15)
        vb.setContentsMargins(20, 20, 20, 20)
        
        hdr = QLabel(" CyberSub - استخراج وترجمة الترجمات")
        hdr.setFont(QFont("Arial", 20, QFont.Bold))
        hdr.setAlignment(Qt.AlignCenter)
        hdr.setStyleSheet("color: #2c3e50; padding: 15px; background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3498db, stop:1 #2ecc71); border-radius: 10px; color: white;")
        vb.addWidget(hdr)
        
        grp1 = QGroupBox("📥 استخراج الترجمات من الفيديو")
        lay1 = QVBoxLayout()
        lay1.setSpacing(12)
        
        hb1 = QHBoxLayout()
        self.vid_input = QLineEdit()
        self.vid_input.setPlaceholderText("اختر ملف الفيديو...")
        btn1 = QPushButton("📂 اختر فيديو")
        btn1.clicked.connect(self.select_video)
        hb1.addWidget(self.vid_input, 3)
        hb1.addWidget(btn1, 1)
        lay1.addLayout(hb1)
        
        hb2 = QHBoxLayout()
        
        vb1 = QVBoxLayout()
        vb1.addWidget(QLabel("⚙️ حجم النموذج:"))
        self.mdl_sel = QComboBox()

        opts = {
            "tiny": "الأسرع (دقة جيدة) - حجم ~75 MB",
            "base": "متوازن (موصى به) - حجم ~142 MB",
            "small": "دقة أعلى (أبطأ قليلاً) - حجم ~466 MB",
            "medium": "دقة عالية جداً (يحتاج ذاكرة) - حجم ~1.5 GB",
            "large": "الأدق (بطيء ويحتاج GPU قوي) - حجم ~2.9 GB"
        }

        cache = Path.home() / ".cache" / "whisper"

        for k, v in opts.items():
            chk = cache / f"{k}.pt"
            if chk.exists():
                v += " ✅"
            txt = f"{k} - {v}"
            
            self.mdl_sel.addItem(txt, k)
            self.mdl_sel.setItemData(self.mdl_sel.count() - 1, v, Qt.ToolTipRole)

        self.mdl_sel.setCurrentIndex(1)
        vb1.addWidget(self.mdl_sel)
        hb2.addLayout(vb1)
        
        vb2 = QVBoxLayout()
        vb2.addWidget(QLabel("🌐 اللغة (اختياري):"))
        self.lng_sel = QComboBox()
        self.lng_sel.addItems(["تلقائي", "ar", "en", "fr", "es", "de", "it", "pt", "ru", "ja", "ko", "zh"])
        vb2.addWidget(self.lng_sel)
        hb2.addLayout(vb2)
        
        vb3 = QVBoxLayout()
        vb3.addWidget(QLabel("📄 تنسيق الملف:"))
        self.fmt_sel = QComboBox()
        self.fmt_sel.addItems(["srt", "ass", "txt"])
        vb3.addWidget(self.fmt_sel)
        hb2.addLayout(vb3)
        
        lay1.addLayout(hb2)
        
        hb3 = QHBoxLayout()
        self.auto_trans_chk = QCheckBox("🔄 ترجمة تلقائياً بعد الاستخراج إلى:")
        self.auto_trans_chk.setChecked(False)
        self.tgt_lng = QComboBox()
        self.tgt_lng.addItems([
            "ar (العربية)", "en (English)", "fr (Français)", 
            "es (Español)", "de (Deutsch)", "it (Italiano)",
            "pt (Português)", "ru (Русский)", "ja (日本語)",
            "ko (한국어)", "zh-CN (中文)"
        ])
        self.tgt_lng.setEnabled(False)
        self.auto_trans_chk.stateChanged.connect(
            lambda st: self.tgt_lng.setEnabled(st == Qt.Checked)
        )
        hb3.addWidget(self.auto_trans_chk, 2)
        hb3.addWidget(self.tgt_lng, 1)
        lay1.addLayout(hb3)
        
        self.btn_extract = QPushButton(" استخراج الترجمات")
        self.btn_extract.clicked.connect(self.exec_extract)
        self.btn_extract.setMinimumHeight(45)
        lay1.addWidget(self.btn_extract)
        
        grp1.setLayout(lay1)
        vb.addWidget(grp1)
        
        grp2 = QGroupBox("🌍 ترجمة ملفات SRT/ASS")
        lay2 = QVBoxLayout()
        lay2.setSpacing(12)
        
        hb4 = QHBoxLayout()
        self.sub_input = QLineEdit()
        self.sub_input.setPlaceholderText("اختر ملف SRT/ASS...")
        btn2 = QPushButton("📂 اختر ملف")
        btn2.clicked.connect(self.select_sub)
        hb4.addWidget(self.sub_input, 3)
        hb4.addWidget(btn2, 1)
        lay2.addLayout(hb4)
        
        hb5 = QHBoxLayout()
        hb5.addWidget(QLabel(" الترجمة إلى:"))
        self.trans_lng = QComboBox()
        self.trans_lng.addItems([
            "ar (العربية)", "en (English)", "fr (Français)", 
            "es (Español)", "de (Deutsch)", "it (Italiano)",
            "pt (Português)", "ru (Русский)", "ja (日本語)",
            "ko (한국어)", "zh-CN (中文)"
        ])
        hb5.addWidget(self.trans_lng)
        lay2.addLayout(hb5)
        
        self.btn_trans = QPushButton("🌐 ترجمة الملف")
        self.btn_trans.clicked.connect(self.exec_trans)
        self.btn_trans.setMinimumHeight(45)
        self.btn_trans.setStyleSheet("QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #f39c12, stop:1 #e67e22); } QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #e67e22, stop:1 #d35400); }")
        lay2.addWidget(self.btn_trans)
        
        grp2.setLayout(lay2)
        vb.addWidget(grp2)
        
        prog_box = QVBoxLayout()
        prog_box.setSpacing(8)
        
        self.pbar = QProgressBar()
        self.pbar.setMaximum(100)
        self.pbar.setValue(0)
        self.pbar.setFormat("%p%")
        self.pbar.setTextVisible(True)
        self.pbar.hide()
        prog_box.addWidget(self.pbar)
        
        self.pct_lbl = QLabel("")
        self.pct_lbl.setAlignment(Qt.AlignCenter)
        self.pct_lbl.setStyleSheet("font-size: 13px; font-weight: bold; color: #27ae60; padding: 5px;")
        self.pct_lbl.hide()
        prog_box.addWidget(self.pct_lbl)
    
        self.time_lbl = QLabel("⏱️ مدة التنفيذ: 00:00")

        self.time_lbl.setAlignment(Qt.AlignCenter)
        self.time_lbl.setStyleSheet("font-size: 12px; color: #555")
        self.time_lbl.hide()
        prog_box.addWidget(self.time_lbl)
        
        vb.addLayout(prog_box)
        
        lbl1 = QLabel("📋 سجل العمليات:")
        lbl1.setStyleSheet("font-weight: bold; color: #34495e;")
        vb.addWidget(lbl1)
        
        self.logger = QTextEdit()
        self.logger.setReadOnly(True)
        self.logger.setMaximumHeight(140)
        vb.addWidget(self.logger)
        
        lbl2 = QLabel("💡 النموذج الصغير (tiny/base) سريع، النماذج الكبيرة أكثر دقة")
        lbl2.setStyleSheet("color: #7f8c8d; font-style: italic; padding: 5px;")
        lbl2.setAlignment(Qt.AlignCenter)
        vb.addWidget(lbl2)
        
        lbl3 = QLabel(
            'Developed by <b>Waheeb Al-Humaeri</b><br>'
            'Follow me on: '
            '<a href="https://t.me/WAT4F" style="color: #3498db;">Telegram</a> | '
            '<a href="https://www.youtube.com/@cyber_code1" style="color: #e74c3c;">YouTube</a> | '
            '<a href="https://x.com/wa__cys" style="color: #1da1f2;">X</a> | '
            '<a href="https://www.facebook.com/waheeb71" style="color: #4267B2;">Facebook</a>'
        )
        lbl3.setOpenExternalLinks(True)
        lbl3.setAlignment(Qt.AlignCenter)
        lbl3.setStyleSheet("color: #34495e; font-size: 11px; padding: 10px; background-color: #ecf0f1; border-radius: 5px;")
        vb.addWidget(lbl3)
    
    def refresh_pbar(self, val):
        self.pbar.setValue(val)
        
        if val < 30:
            clr = "#e74c3c"
        elif val < 70:
            clr = "#f39c12"
        else:
            clr = "#27ae60"
        
        self.pct_lbl.setText(f"⏳ التقدم: {val}%")
        self.pct_lbl.setStyleSheet(f"font-size: 14px; font-weight: bold; color: {clr}; padding: 5px;")
    
    def verify_setup(self):
        cfg = Path.home() / ".whisper_extractor" / "config.json"
        
        if not cfg.exists():
            self.append_log("🔧 المرة الأولى: جاري تثبيت المتطلبات...")
            self.run_setup()
        else:
            self.append_log("✅ مرحباً بك! التطبيق جاهز للاستخدام.")
    
    def run_setup(self):
        self.btn_extract.setEnabled(False)
        self.btn_trans.setEnabled(False)
        self.pbar.show()
        self.pct_lbl.show()
        
        self.setup_worker = SetupThread()
        self.setup_worker.progress.connect(self.append_log)
        self.setup_worker.finished.connect(self.handle_setup)
        self.setup_worker.start()
    
    def handle_setup(self, ok, msg):
        self.pbar.hide()
        self.pct_lbl.hide()
        self.btn_extract.setEnabled(True)
        self.btn_trans.setEnabled(True)
        
        if ok:
            cfg = Path.home() / ".whisper_extractor" / "config.json"
            cfg.parent.mkdir(parents=True, exist_ok=True)
            with open(cfg, 'w') as f:
                json.dump({"installed": True}, f)
            
            QMessageBox.information(self, "✅ نجح التثبيت", msg)
            self.append_log("✅ " + msg)
        else:
            QMessageBox.critical(self, "❌ فشل التثبيت", msg)
            self.append_log("❌ " + msg)
    
    def select_video(self):
        fp, _ = QFileDialog.getOpenFileName(
            self, "اختر ملف فيديو",
            "", "Video Files (*.mp4 *.avi *.mkv *.mov *.flv *.wmv);;All Files (*.*)"
        )
        if fp:
            self.vid_input.setText(fp)
            self.append_log(f"📹 تم اختيار الفيديو: {Path(fp).name}")
    
    def select_sub(self):
        fp, _ = QFileDialog.getOpenFileName(
            self, "اختر ملف ترجمة",
            "", "Subtitle Files (*.srt *.ass);;All Files (*.*)"
        )
        if fp:
            self.sub_input.setText(fp)
            self.append_log(f"📄 تم اختيار ملف الترجمة: {Path(fp).name}")
    
    def exec_extract(self):
        vp = self.vid_input.text()
        
        if not vp or not Path(vp).exists():
            QMessageBox.warning(self, "⚠️ تنبيه", "الرجاء اختيار ملف فيديو صحيح")
            return
        
        vfile = Path(vp)
        parent_dir = str(vfile.parent)
        stem = vfile.stem
        
        ext = self.fmt_sel.currentText()
        
        outp, _ = QFileDialog.getSaveFileName(
            self, "حفظ ملف الترجمة",
            f"{parent_dir}/{stem}.{ext}",
            f"{ext.upper()} Files (*.{ext});;All Files (*.*)"
        )
        
        if not outp:
            return
        
        mdl = self.mdl_sel.currentData()
        lng = None if self.lng_sel.currentText() == "تلقائي" else self.lng_sel.currentText()
        
        self.append_log(f"▶️ بدء الاستخراج من: {vfile.name}")
        self.append_log(f"⚙️ النموذج: {mdl}, اللغة: {lng or 'تلقائي'}")
        
        self.btn_extract.setEnabled(False)
        self.btn_trans.setEnabled(False)
        self.pbar.show()
        self.pbar.setValue(0)
        self.pct_lbl.show()
        self.refresh_pbar(0)
        self.start_tmr()
        
        self.worker1 = TranscriptionThread(
            vp, outp, ext, mdl, lng
        )
        self.worker1.progress.connect(self.append_log)
        self.worker1.progress_percent.connect(self.refresh_pbar)
        self.worker1.finished.connect(self.handle_extract)
        self.worker1.start()
    
    def handle_extract(self, ok, msg, outp, lang_det):
        self.pbar.hide()
        self.pct_lbl.hide()
        self.btn_extract.setEnabled(True)
        self.btn_trans.setEnabled(True)
        self.stop_tmr()

        
        if ok:
            QMessageBox.information(self, "✅ نجح الاستخراج", msg)
            self.append_log("✅ " + msg)
            
            if outp:
                fld = str(Path(outp).parent)
                try:
                    if sys.platform == 'win32':
                        os.startfile(fld)
                    elif sys.platform == 'darwin':
                        subprocess.run(['open', fld])
                    else:
                        subprocess.run(['xdg-open', fld])
                except Exception as e:
                    self.append_log(f"⚠️ تعذر فتح المجلد: {e}")
                
                if self.auto_trans_chk.isChecked() and outp.endswith(('.srt', '.ass')):
                    self.append_log("🔄 بدء الترجمة التلقائية...")
                    QTimer.singleShot(500, lambda: self.do_auto_trans(outp, lang_det))
        else:
            QMessageBox.critical(self, "❌ فشل الاستخراج", msg)
            self.append_log("❌ " + msg)
    
    def do_auto_trans(self, inp, src_lng):
        tgt_full = self.tgt_lng.currentText()
        tgt = tgt_full.split()[0]
        
        if src_lng == tgt:
            self.append_log(f"⚠️ اللغة المكتشفة ({src_lng}) مطابقة للغة المستهدفة. تم تخطي الترجمة.")
            return
        
        base = Path(inp).stem
        ext = Path(inp).suffix
        outp = Path(inp).parent / f"{base}_translated_{tgt}{ext}"
        
        self.append_log(f"🌐 ترجمة تلقائية من {src_lng} إلى {tgt}...")
        
        self.btn_extract.setEnabled(False)
        self.btn_trans.setEnabled(False)
        self.pbar.show()
        self.pbar.setValue(0)
        self.pct_lbl.show()
        self.refresh_pbar(0)
        
        self.worker2 = TranslationThread(str(inp), str(outp), tgt)
        self.worker2.progress.connect(self.append_log)
        self.worker2.progress_percent.connect(self.refresh_pbar)
        self.worker2.finished.connect(self.handle_trans)
        self.worker2.start()
    
    def exec_trans(self):
        sp = self.sub_input.text()
        
        if not sp or not Path(sp).exists():
            QMessageBox.warning(self, "⚠️ تنبيه", "الرجاء اختيار ملف ترجمة صحيح")
            return
        
        tgt_full = self.trans_lng.currentText()
        tgt = tgt_full.split()[0]
        
        sfile = Path(sp)
        parent_dir = str(sfile.parent)
        base = sfile.stem
        ext = sfile.suffix
        
        def_out = f"{parent_dir}/{base}{ext}"
        
        outp, _ = QFileDialog.getSaveFileName(
            self,
            "حفظ الملف المترجم (يمكنك الاستبدال أو اختيار اسم جديد)",
            def_out,
            f"Subtitle Files (*{ext});;All Files (*.*)"
        )
        
        if not outp:
            return
        
        self.append_log(f"🌐 بدء ترجمة: {Path(sp).name} إلى {tgt}")
        
        self.btn_extract.setEnabled(False)
        self.btn_trans.setEnabled(False)
        self.pbar.show()
        self.pbar.setValue(0)
        self.pct_lbl.show()
        self.refresh_pbar(0)
        
        self.worker2 = TranslationThread(sp, outp, tgt)
        self.worker2.progress.connect(self.append_log)
        self.worker2.progress_percent.connect(self.refresh_pbar)
        self.worker2.finished.connect(self.handle_trans)
        self.worker2.start()

    def handle_trans(self, ok, msg, outp):
        self.pbar.hide()
        self.pct_lbl.hide()
        self.btn_extract.setEnabled(True)
        self.btn_trans.setEnabled(True)
        
        if ok:
            QMessageBox.information(self, "✅ نجحت الترجمة", msg)
            self.append_log("✅ " + msg)
            
            if outp:
                fld = str(Path(outp).parent)
                try:
                    if sys.platform == 'win32':
                        os.startfile(fld)
                    elif sys.platform == 'darwin':
                        subprocess.run(['open', fld])
                    else:
                        subprocess.run(['xdg-open', fld])
                except Exception as e:
                    self.append_log(f"⚠️ تعذر فتح المجلد: {e}")
        else:
            QMessageBox.critical(self, "❌ فشلت الترجمة", msg)
            self.append_log("❌ " + msg)
   

    def start_tmr(self):
        self.t0 = datetime.now()
        self.time_lbl.show()
        self.tmr.start(1000)

    def stop_tmr(self):
        self.tmr.stop()
        self.time_lbl.hide()

    def refresh_time(self):
        if self.t0:
            delta = datetime.now() - self.t0
            m, s = divmod(int(delta.total_seconds()), 60)
            self.time_lbl.setText(f"⏱️ الوقت المنقضي: {m:02d}:{s:02d}")

    def append_log(self, txt):
        self.logger.append(txt)
        self.logger.verticalScrollBar().setValue(
            self.logger.verticalScrollBar().maximum()
        )
        QApplication.processEvents()


def main():
    app = QApplication(sys.argv)
    
    app.setLayoutDirection(Qt.RightToLeft)
    
    ico = app_root / "icon.ico"
    if ico.exists():
        app.setWindowIcon(QIcon(str(ico)))
    
    splash = SplashScreen()
    
    splash.show()
    splash.showMessage("جارِ تحميل المكتبات...")
    app.processEvents()
    
    win = MainWindow()
    splash.finish(win) 
    QTimer.singleShot(2000, splash.close)
    QTimer.singleShot(2000, win.show)
    
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()