import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import threading
import time
import io
import os
import sys
import math
import random

try:
    from PIL import Image, ImageTk
except ImportError:
    messagebox.showerror(
        "Thiếu thư viện",
        "Chưa cài Pillow.\n\nChạy:\npip install pillow"
    )
    sys.exit(1)


class ClickPoint:
    def __init__(self, point_id, x, y, delay_ms=50, enabled=True, radius=0, name=""):
        self.id = point_id
        self.x = int(x)
        self.y = int(y)
        self.delay_ms = int(delay_ms)
        self.enabled = bool(enabled)
        self.radius = int(radius)
        self.name = name or f"Điểm {point_id}"


class PointEditDialog(tk.Toplevel):
    def __init__(self, parent, point, on_save, is_new=False, app=None):
        super().__init__(parent)
        self.point = point
        self.on_save = on_save
        self.is_new = is_new
        self.app = app

        title_prefix = "➕ Thêm điểm mới" if is_new else f"✏️ Chỉnh sửa {point.name}"
        self.title(title_prefix)
        self.geometry("400x380")
        self.resizable(False, False)
        self.transient(parent)

        if self.app:
            self.app.active_dialog = self

        self.name_var = tk.StringVar(value=point.name)
        self.x_var = tk.StringVar(value=str(point.x))
        self.y_var = tk.StringVar(value=str(point.y))
        self.delay_var = tk.StringVar(value=str(point.delay_ms))
        self.radius_var = tk.StringVar(value=str(point.radius))
        self.enabled_var = tk.BooleanVar(value=point.enabled)
        self.pick_hint_var = tk.StringVar(value=f"📍 Tọa độ hiện tại: ({point.x}, {point.y})")

        self.build_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        if self.app:
            self.app.set_temp_marker(self.point.x, self.point.y)

    def build_ui(self):
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)

        # Banner hướng dẫn chọn tọa độ
        banner = ttk.LabelFrame(frame, text="💡 Hướng dẫn lấy tọa độ", padding=6)
        banner.pack(fill="x", pady=(0, 8))

        ttk.Label(
            banner,
            text="🎯 CLICK TRỰC TIẾP LÊN MÀN HÌNH BÊN DƯỚI\nđể lấy vị trí tọa độ (X, Y) tự động!",
            font=("Segoe UI", 9, "bold"),
            foreground="#0066cc",
            justify="center"
        ).pack(fill="x")

        self.pick_status_lbl = ttk.Label(
            banner,
            textvariable=self.pick_hint_var,
            font=("Segoe UI", 9, "italic"),
            foreground="#28a745"
        )
        self.pick_status_lbl.pack(pady=(3, 0))

        # Form nhập liệu
        form_frame = ttk.Frame(frame)
        form_frame.pack(fill="both", expand=True)

        grid_kwargs = {"sticky": "w", "pady": 3}

        ttk.Label(form_frame, text="Tên điểm:").grid(row=0, column=0, **grid_kwargs)
        ttk.Entry(form_frame, textvariable=self.name_var, width=22).grid(row=0, column=1, **grid_kwargs)

        ttk.Label(form_frame, text="Tọa độ X:").grid(row=1, column=0, **grid_kwargs)
        ttk.Entry(form_frame, textvariable=self.x_var, width=15).grid(row=1, column=1, **grid_kwargs)

        ttk.Label(form_frame, text="Tọa độ Y:").grid(row=2, column=0, **grid_kwargs)
        ttk.Entry(form_frame, textvariable=self.y_var, width=15).grid(row=2, column=1, **grid_kwargs)

        ttk.Label(form_frame, text="Thời gian trễ (ms):").grid(row=3, column=0, **grid_kwargs)
        ttk.Entry(form_frame, textvariable=self.delay_var, width=15).grid(row=3, column=1, **grid_kwargs)

        ttk.Label(form_frame, text="Vùng ngẫu nhiên (px):").grid(row=4, column=0, **grid_kwargs)
        ttk.Entry(form_frame, textvariable=self.radius_var, width=15).grid(row=4, column=1, **grid_kwargs)

        ttk.Label(form_frame, text="Trạng thái:").grid(row=5, column=0, **grid_kwargs)
        ttk.Checkbutton(form_frame, text="Kích hoạt (Bật)", variable=self.enabled_var).grid(row=5, column=1, **grid_kwargs)

        btn_box = ttk.Frame(frame)
        btn_box.pack(fill="x", pady=(10, 0))

        save_btn_text = "💾 Thêm điểm" if self.is_new else "💾 Lưu thay đổi"
        ttk.Button(btn_box, text=save_btn_text, command=self.save).pack(side="left", padx=5)
        ttk.Button(btn_box, text="❌ Hủy", command=self.on_close).pack(side="left", padx=5)

    def update_coords(self, x, y):
        self.x_var.set(str(x))
        self.y_var.set(str(y))
        self.pick_hint_var.set(f"📍 Đã lấy từ màn hình: ({x}, {y})")

    def save(self):
        try:
            name = self.name_var.get().strip()
            x = int(self.x_var.get())
            y = int(self.y_var.get())
            delay = int(self.delay_var.get())
            radius = int(self.radius_var.get())
            if delay < 0 or radius < 0 or x < 0 or y < 0:
                raise ValueError

            self.point.name = name or f"Điểm {self.point.id}"
            self.point.x = x
            self.point.y = y
            self.point.delay_ms = delay
            self.point.radius = radius
            self.point.enabled = self.enabled_var.get()

            if self.on_save:
                self.on_save(self.point)

            self.cleanup()
            self.destroy()
        except ValueError:
            messagebox.showerror("Lỗi nhập liệu", "Vui lòng nhập các giá trị số hợp lệ (>= 0).", parent=self)

    def cleanup(self):
        if self.app:
            if self.app.active_dialog == self:
                self.app.active_dialog = None
            self.app.clear_temp_marker()

    def on_close(self):
        self.cleanup()
        self.destroy()


class TikTokClicker:
    def __init__(self, root):
        self.root = root
        self.root.title("TikTok Click - ADB (USB / Wi-Fi / Bluetooth)")
        self.root.geometry("1150x850")
        self.root.minsize(900, 700)

        self.running = False
        self.adb_shell = None

        # Multi-Point Management State
        self.points = []
        self.next_point_id = 1
        self.selected_point_id = None
        self.dragging_point = None
        self.is_dragging = False

        self.click_mode_var = tk.StringVar(value="sequential")  # "sequential" or "random"

        # Streaming state variables
        self.streaming = False
        self.stream_photo = None
        self.stream_orig_w = 0
        self.stream_orig_h = 0
        self.stream_disp_w = 0
        self.stream_disp_h = 0
        self.stream_img_left = 0
        self.stream_img_top = 0

        self.selected_x = None
        self.selected_y = None

        self.original_width = 0
        self.original_height = 0

        self.display_width = 0
        self.display_height = 0

        self.photo = None

        self.status_var = tk.StringVar(value="Chưa kết nối")
        self.coord_var = tk.StringVar(value="Chưa chọn tọa độ")
        self.click_count_var = tk.StringVar(value="0")

        self.interval_var = tk.StringVar(value="50")
        self.device_var = tk.StringVar(value="")

        # Variables for Wireless Connection (Wi-Fi & Bluetooth)
        self.ip_var = tk.StringVar(value="192.168.1.100:5555")
        self.pair_ip_var = tk.StringVar(value="192.168.1.100:39000")
        self.pair_code_var = tk.StringVar(value="")
        self.wireless_status_var = tk.StringVar(value="🔴 Trạng thái IP: Chưa kết nối")

        self.build_ui()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        # Kiểm tra ADB sau khi giao diện đã hiện
        self.root.after(300, self.check_device)

    # ============================================================
    # ADB Binary Path Resolver
    # ============================================================

    def get_adb_binary(self):
        """
        Tìm đường dẫn adb executable.
        Ưu tiên platform-tools/adb.exe nằm cùng thư mục script.
        """
        script_dir = os.path.dirname(os.path.abspath(__file__))
        local_adb = os.path.join(script_dir, "platform-tools", "adb.exe")
        if os.path.exists(local_adb):
            return local_adb
        return "adb"

    # ============================================================
    # UI
    # ============================================================

    def build_ui(self):
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill="x")

        ttk.Label(
            top,
            text="TikTok Clicker",
            font=("Segoe UI", 18, "bold")
        ).pack(anchor="w")

        ttk.Label(
            top,
            text="Python + ADB | Kết nối USB, Wi-Fi & Bluetooth | Live Stream Màn hình",
            font=("Segoe UI", 9)
        ).pack(anchor="w")

        # Connection Frame
        conn_frame = ttk.LabelFrame(
            self.root,
            text="Kết nối Điện thoại (USB / Wi-Fi / Bluetooth)",
            padding=10
        )
        conn_frame.pack(fill="x", padx=10, pady=5)

        # Device selector row
        dev_row = ttk.Frame(conn_frame)
        dev_row.pack(fill="x", pady=(0, 5))

        ttk.Label(dev_row, text="Thiết bị:").pack(side="left", padx=(0, 5))

        self.device_combo = ttk.Combobox(
            dev_row,
            textvariable=self.device_var,
            state="readonly",
            width=28
        )
        self.device_combo.pack(side="left", padx=5)

        ttk.Button(
            dev_row,
            text="🔄 Làm mới",
            command=self.check_device
        ).pack(side="left", padx=3)

        ttk.Button(
            dev_row,
            text="📸 Lấy màn hình",
            command=self.take_screenshot
        ).pack(side="left", padx=3)

        self.stream_btn = ttk.Button(
            dev_row,
            text="🎥 Bật Live Stream",
            command=self.toggle_stream
        )
        self.stream_btn.pack(side="left", padx=3)

        ttk.Label(
            dev_row,
            textvariable=self.status_var,
            font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=10)

        ttk.Button(
            dev_row,
            text="❓ Hướng dẫn",
            command=self.show_help
        ).pack(side="right")

        # Notebook for Wireless (Wi-Fi & Bluetooth) options
        notebook = ttk.Notebook(conn_frame)
        notebook.pack(fill="x", expand=True, pady=(5, 0))

        # Tab 1: Wi-Fi / Bluetooth IP Connect & TCP Mode
        tab_wifi = ttk.Frame(notebook, padding=8)
        notebook.add(tab_wifi, text=" Kết nối IP (Wi-Fi / Bluetooth) ")

        r1 = ttk.Frame(tab_wifi)
        r1.pack(fill="x", pady=2)

        ttk.Label(r1, text="Địa chỉ IP & Port:").pack(side="left", padx=(0, 5))
        self.ip_entry = ttk.Entry(r1, textvariable=self.ip_var, width=22)
        self.ip_entry.pack(side="left", padx=5)

        ttk.Button(
            r1,
            text="🔗 Kết nối IP",
            command=self.connect_wireless
        ).pack(side="left", padx=3)

        ttk.Button(
            r1,
            text="❌ Ngắt kết nối",
            command=self.disconnect_wireless
        ).pack(side="left", padx=3)

        ttk.Button(
            r1,
            text="📶 Bật ADB Wireless (Port 5555)",
            command=self.enable_tcpip
        ).pack(side="left", padx=10)

        # Row 2: Wireless Status Banner
        r1_status = ttk.Frame(tab_wifi, padding=(0, 6, 0, 0))
        r1_status.pack(fill="x")

        ttk.Label(
            r1_status,
            text="Trạng thái không dây:",
            font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=(0, 5))

        ttk.Label(
            r1_status,
            textvariable=self.wireless_status_var,
            font=("Segoe UI", 9, "bold"),
            foreground="#0066cc"
        ).pack(side="left", padx=5)

        # Tab 2: Android 11+ Wireless Pairing
        tab_pair = ttk.Frame(notebook, padding=8)
        notebook.add(tab_pair, text=" Ghép đôi (Android 11+) ")

        r2 = ttk.Frame(tab_pair)
        r2.pack(fill="x", pady=2)

        ttk.Label(r2, text="IP:Port Ghép đôi:").pack(side="left", padx=(0, 5))
        ttk.Entry(r2, textvariable=self.pair_ip_var, width=20).pack(side="left", padx=5)

        ttk.Label(r2, text="Mã ghép đôi (6 số):").pack(side="left", padx=(10, 5))
        ttk.Entry(r2, textvariable=self.pair_code_var, width=10).pack(side="left", padx=5)

        ttk.Button(
            r2,
            text="🔑 Ghép đôi",
            command=self.pair_wireless
        ).pack(side="left", padx=10)

        # Settings & Multi-Point Management Frame
        setting_frame = ttk.LabelFrame(
            self.root,
            text="🎯 Quản lý Đa điểm Click & Cấu hình",
            padding=8
        )
        setting_frame.pack(fill="x", padx=10, pady=5)

        # Top option bar inside setting_frame
        top_opts = ttk.Frame(setting_frame)
        top_opts.pack(fill="x", pady=(0, 6))

        ttk.Label(top_opts, text="Chế độ click:", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 5))

        ttk.Radiobutton(
            top_opts,
            text="🔄 Theo thứ tự (1 ➔ 2 ➔ 3...)",
            variable=self.click_mode_var,
            value="sequential"
        ).pack(side="left", padx=5)

        ttk.Radiobutton(
            top_opts,
            text="🎲 Ngẫu nhiên chọn điểm",
            variable=self.click_mode_var,
            value="random"
        ).pack(side="left", padx=5)

        ttk.Label(top_opts, text="Trễ mặc định / Stream (ms):").pack(side="left", padx=(15, 5))
        ttk.Entry(top_opts, textvariable=self.interval_var, width=7).pack(side="left", padx=3)

        ttk.Label(top_opts, textvariable=self.coord_var, font=("Segoe UI", 9, "bold"), foreground="#0066cc").pack(side="right", padx=5)

        # Table + Toolbar Container
        table_container = ttk.Frame(setting_frame)
        table_container.pack(fill="x", expand=True)

        # Treeview Table for Points
        columns = ("#", "status", "name", "coords", "delay", "radius")
        self.tree = ttk.Treeview(
            table_container,
            columns=columns,
            show="headings",
            height=4,
            selectmode="browse"
        )

        self.tree.heading("#", text="#")
        self.tree.heading("status", text="Trạng thái")
        self.tree.heading("name", text="Tên điểm")
        self.tree.heading("coords", text="Tọa độ (X, Y)")
        self.tree.heading("delay", text="Thời gian trễ")
        self.tree.heading("radius", text="Vùng ngẫu nhiên")

        self.tree.column("#", width=35, anchor="center")
        self.tree.column("status", width=80, anchor="center")
        self.tree.column("name", width=120, anchor="w")
        self.tree.column("coords", width=120, anchor="center")
        self.tree.column("delay", width=90, anchor="center")
        self.tree.column("radius", width=100, anchor="center")

        tree_scroll = ttk.Scrollbar(table_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=tree_scroll.set)

        self.tree.pack(side="left", fill="both", expand=True)
        tree_scroll.pack(side="left", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)
        self.tree.bind("<Double-1>", self.on_tree_double_click)

        # Toolbar Buttons next to Treeview
        toolbar = ttk.Frame(table_container, padding=(8, 0, 0, 0))
        toolbar.pack(side="left", fill="y")

        ttk.Button(toolbar, text="➕ Thêm điểm", command=self.prompt_add_point, width=12).grid(row=0, column=0, padx=2, pady=2)
        ttk.Button(toolbar, text="✏️ Chỉnh sửa", command=self.edit_selected_point, width=12).grid(row=0, column=1, padx=2, pady=2)

        ttk.Button(toolbar, text="🔘 Bật / Tắt", command=self.toggle_point_enabled, width=12).grid(row=1, column=0, padx=2, pady=2)
        ttk.Button(toolbar, text="❌ Xóa điểm", command=self.delete_selected_point, width=12).grid(row=1, column=1, padx=2, pady=2)

        ttk.Button(toolbar, text="⬆️ Lên", command=self.move_point_up, width=12).grid(row=2, column=0, padx=2, pady=2)
        ttk.Button(toolbar, text="⬇️ Xuống", command=self.move_point_down, width=12).grid(row=2, column=1, padx=2, pady=2)

        ttk.Button(toolbar, text="🗑️ Xóa tất cả", command=self.clear_all_points, width=25).grid(row=3, column=0, columnspan=2, padx=2, pady=2)

        # Bottom Control Bar inside setting_frame (Start / Stop & Counter)
        ctrl_bar = ttk.Frame(setting_frame, padding=(0, 6, 0, 0))
        ctrl_bar.pack(fill="x")

        self.start_button = ttk.Button(
            ctrl_bar,
            text="▶ BẮT ĐẦU CLICK",
            command=self.start_clicking
        )
        self.start_button.pack(side="left", ipadx=15, ipady=6)

        self.stop_button = ttk.Button(
            ctrl_bar,
            text="■ DỪNG",
            command=self.stop_clicking
        )
        self.stop_button.pack(side="left", padx=8, ipadx=15, ipady=6)

        ttk.Label(ctrl_bar, text="Số lần click:").pack(side="left", padx=(15, 3))
        ttk.Label(ctrl_bar, textvariable=self.click_count_var, font=("Segoe UI", 12, "bold"), foreground="#d9534f").pack(side="left")

        ttk.Label(
            ctrl_bar,
            text="💡 Click trên hình hoặc Kéo-Thả để di chuyển điểm click!",
            font=("Segoe UI", 9, "italic"),
            foreground="#555555"
        ).pack(side="right", padx=5)

        # Container for Screen & Stream frames (2 ô dọc nằm cạnh nhau)
        self.screen_container = ttk.Frame(self.root)
        self.screen_container.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(0, 5)
        )

        # Static Screenshot area (Bên trái)
        self.screen_frame = ttk.LabelFrame(
            self.screen_container,
            text="📷 Màn hình chụp tĩnh (Click để thêm điểm, Kéo để di chuyển)",
            padding=5
        )
        self.screen_frame.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(0, 3)
        )

        self.canvas = tk.Canvas(
            self.screen_frame,
            background="black",
            highlightthickness=0
        )
        self.canvas.pack(
            fill="both",
            expand=True
        )

        self.canvas.bind("<ButtonPress-1>", self.on_canvas_press)
        self.canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_canvas_release)

        # Live Stream area (Bên phải - Có thể Bật/Tắt)
        self.stream_frame = ttk.LabelFrame(
            self.screen_container,
            text="🎥 Live Stream - Màn hình điện thoại thời gian thực",
            padding=5
        )

        self.stream_canvas = tk.Canvas(
            self.stream_frame,
            background="black",
            highlightthickness=0
        )
        self.stream_canvas.pack(
            fill="both",
            expand=True
        )

        self.stream_canvas.bind("<ButtonPress-1>", self.on_stream_canvas_press)
        self.stream_canvas.bind("<B1-Motion>", self.on_stream_canvas_drag)
        self.stream_canvas.bind("<ButtonRelease-1>", self.on_stream_canvas_release)

        # Status bottom
        self.bottom_status = ttk.Label(
            self.root,
            text="Sẵn sàng",
            relief="sunken",
            anchor="w"
        )
        self.bottom_status.pack(
            fill="x",
            side="bottom"
        )

    # ============================================================
    # Live Stream Functionality
    # ============================================================

    def toggle_stream(self):
        if self.streaming:
            self.stop_stream()
        else:
            self.start_stream()

    def start_stream(self):
        device = self.get_device()
        if not device:
            messagebox.showwarning(
                "Chưa chọn thiết bị",
                "Không tìm thấy điện thoại kết nối để bật Live Stream."
            )
            return

        self.streaming = True
        self.stream_btn.config(text="⏸️ Tắt Live Stream")
        self.stream_frame.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(3, 0)
        )
        self.bottom_status.config(text="Đã bật Live Stream màn hình điện thoại (Hiển thị song song 2 bên)...")

        threading.Thread(
            target=self._stream_loop,
            daemon=True
        ).start()

    def stop_stream(self):
        self.streaming = False
        self.stream_btn.config(text="🎥 Bật Live Stream")
        self.stream_frame.pack_forget()
        self.bottom_status.config(text="Đã tắt Live Stream.")

    def _stream_loop(self):
        adb_bin = self.get_adb_binary()

        while self.streaming:
            device = self.get_device()
            if not device:
                self.root.after(0, self.stop_stream)
                break

            try:
                result = subprocess.run(
                    [
                        adb_bin,
                        "-s",
                        device,
                        "exec-out",
                        "screencap",
                        "-p"
                    ],
                    capture_output=True,
                    timeout=4
                )

                if result.returncode == 0 and result.stdout:
                    image = Image.open(io.BytesIO(result.stdout)).convert("RGB")
                    if self.streaming:
                        self.root.after(
                            0,
                            lambda img=image: self.display_stream_screenshot(img)
                        )

                try:
                    stream_delay_ms = max(1, float(self.interval_var.get()))
                except ValueError:
                    stream_delay_ms = 50
                time.sleep(stream_delay_ms / 1000.0)

            except Exception:
                time.sleep(0.2)

    def display_stream_screenshot(self, image):
        if not self.streaming:
            return

        orig_w, orig_h = image.size
        canvas_w = max(self.stream_canvas.winfo_width(), 200)
        canvas_h = max(self.stream_canvas.winfo_height(), 200)

        max_w = canvas_w - 10
        max_h = canvas_h - 10

        scale = min(max_w / orig_w, max_h / orig_h, 1.0)
        disp_w = int(orig_w * scale)
        disp_h = int(orig_h * scale)

        if scale != 1.0:
            disp_img = image.resize((disp_w, disp_h), Image.Resampling.LANCZOS)
        else:
            disp_img = image

        self.stream_photo = ImageTk.PhotoImage(disp_img)
        self.stream_canvas.delete("all")

        img_left = (canvas_w - disp_w) / 2
        img_top = (canvas_h - disp_h) / 2

        self.stream_canvas.create_image(
            canvas_w // 2,
            canvas_h // 2,
            image=self.stream_photo,
            anchor="center"
        )

        self.stream_orig_w = orig_w
        self.stream_orig_h = orig_h
        self.stream_disp_w = disp_w
        self.stream_disp_h = disp_h
        self.stream_img_left = img_left
        self.stream_img_top = img_top

        self.render_points_on_stream_canvas()

    # ============================================================
    # ADB Execution & Wireless Connections
    # ============================================================

    def adb_command(self, args, timeout=10):
        """
        Chạy một lệnh adb.
        """
        try:
            adb_bin = self.get_adb_binary()
            result = subprocess.run(
                [adb_bin] + args,
                capture_output=True,
                timeout=timeout
            )

            return result.returncode, result.stdout, result.stderr

        except FileNotFoundError:
            return -1, b"", b"ADB_NOT_FOUND"

        except subprocess.TimeoutExpired:
            return -2, b"", b"ADB_TIMEOUT"

        except Exception as e:
            return -3, b"", str(e).encode()

    def get_all_adb_devices(self):
        """
        Lấy tất cả các thiết bị ADB kèm trạng thái (device, unauthorized, offline, v.v.).
        Trả về danh sách dict: [{"serial": ..., "state": ..., "is_wireless": bool}]
        """
        code, out, err = self.adb_command(
            ["devices"],
            timeout=5
        )

        if code != 0:
            return []

        lines = out.decode(
            "utf-8",
            errors="ignore"
        ).splitlines()

        devices = []

        for line in lines:
            line = line.strip()

            if not line or line.startswith("List of devices"):
                continue

            parts = line.split()

            if len(parts) >= 2:
                serial = parts[0]
                state = parts[1]
                is_wireless = ":" in serial

                devices.append({
                    "serial": serial,
                    "state": state,
                    "is_wireless": is_wireless
                })

        return devices

    def get_devices_list(self):
        """
        Lấy danh sách tất cả các thiết bị ADB đang ở trạng thái sẵn sàng ('device').
        """
        all_devs = self.get_all_adb_devices()
        return [d["serial"] for d in all_devs if d["state"] == "device"]

    def get_device(self):
        """
        Lấy thiết bị đang được chọn trong giao diện hoặc thiết bị sẵn sàng đầu tiên.
        """
        current = self.device_var.get().strip()
        ready_devices = self.get_devices_list()

        if current in ready_devices:
            return current
        if ready_devices:
            self.root.after(0, lambda: self.device_var.set(ready_devices[0]))
            return ready_devices[0]
        return None

    def check_device(self):
        self.status_var.set("Đang kiểm tra...")
        self.bottom_status.config(
            text="Đang kiểm tra kết nối ADB..."
        )

        threading.Thread(
            target=self._check_device_thread,
            daemon=True
        ).start()

    def _check_device_thread(self):
        all_devs = self.get_all_adb_devices()
        ready_devices = [d["serial"] for d in all_devs if d["state"] == "device"]
        unauth_devices = [d["serial"] for d in all_devs if d["state"] == "unauthorized"]
        wireless_ready = [d["serial"] for d in all_devs if d["is_wireless"] and d["state"] == "device"]
        wireless_unauth = [d["serial"] for d in all_devs if d["is_wireless"] and d["state"] == "unauthorized"]

        def update_gui():
            self.device_combo['values'] = ready_devices
            current = self.device_var.get().strip()

            if ready_devices:
                if current not in ready_devices:
                    self.device_var.set(ready_devices[0])

                selected = self.device_var.get()
                self.status_var.set(f"Đã kết nối: {selected}")
                self.bottom_status.config(
                    text=f"Tìm thấy {len(ready_devices)} thiết bị sẵn sàng. Đã chọn: {selected}"
                )
            elif unauth_devices:
                self.device_var.set("")
                self.status_var.set("⚠️ Chờ cấp quyền RSA")
                self.bottom_status.config(
                    text=f"Phát hiện thiết bị [{unauth_devices[0]}] chưa được cấp quyền! Vui lòng bấm 'Cho phép' trên màn hình điện thoại."
                )
            else:
                self.device_var.set("")
                self.status_var.set("Chưa tìm thấy điện thoại")
                self.bottom_status.config(
                    text="Chưa tìm thấy thiết bị. Hãy cắm cáp USB hoặc nhập IP kết nối Wi-Fi/Bluetooth."
                )

            # Cập nhật Trạng thái Kết nối Không dây
            if wireless_ready:
                dev_str = ", ".join(wireless_ready)
                self.wireless_status_var.set(f"🟢 Đã kết nối IP thành công ({dev_str})")
            elif wireless_unauth:
                dev_str = ", ".join(wireless_unauth)
                self.wireless_status_var.set(f"⚠️ Chờ xác nhận RSA trên ĐT ({dev_str})")
            else:
                self.wireless_status_var.set("🔴 Chưa kết nối IP")

        self.root.after(0, update_gui)

    def connect_wireless(self):
        target = self.ip_var.get().strip()
        if not target:
            messagebox.showwarning(
                "Thiếu thông tin",
                "Vui lòng nhập địa chỉ IP & Port (Ví dụ: 192.168.1.100:5555)."
            )
            return

        if ":" not in target:
            target += ":5555"

        # Kiểm tra trước nếu thiết bị đã ở trạng thái kết nối thành công sẵn
        all_devs = self.get_all_adb_devices()
        target_dev = next((d for d in all_devs if d["serial"] == target or target in d["serial"]), None)
        if target_dev and target_dev["state"] == "device":
            self.wireless_status_var.set(f"🟢 Đã kết nối IP thành công ({target})")
            self.check_device()
            messagebox.showinfo(
                "Đã kết nối",
                f"Thiết bị {target} hiện tại đã kết nối thành công và sẵn sàng sử dụng!"
            )
            return

        self.wireless_status_var.set(f"⏳ Đang kết nối tới {target}...")
        self.bottom_status.config(text=f"Đang gửi lệnh kết nối tới IP {target}...")

        def _connect():
            code, out, err = self.adb_command(["connect", target], timeout=10)
            output_str = (out.decode("utf-8", errors="ignore") + err.decode("utf-8", errors="ignore")).strip()
            out_lower = output_str.lower()

            time.sleep(0.5)
            updated_devs = self.get_all_adb_devices()
            check_dev = next((d for d in updated_devs if d["serial"] == target or target in d["serial"]), None)

            # 1. Nếu thiết bị đã hiển thị ở trạng thái 'device' trong adb devices -> THÀNH CÔNG!
            if check_dev and check_dev["state"] == "device":
                self.root.after(
                    0,
                    lambda: (
                        self.wireless_status_var.set(f"🟢 Đã kết nối IP thành công ({target})"),
                        messagebox.showinfo("Thành công", f"Đã kết nối không dây thành công tới {target}!")
                    )
                )

            # 2. Nếu thiết bị ở trạng thái 'unauthorized' hoặc output có chữ failed to authenticate -> Cảnh báo RSA
            elif (check_dev and check_dev["state"] == "unauthorized") or "failed to authenticate" in out_lower or "unauthorized" in out_lower:
                msg = (
                    f"Đã gửi yêu cầu kết nối tới {target} nhưng điện thoại báo 'unauthorized'!\n\n"
                    "👉 VUI LÒNG MỞ MÀN HÌNH ĐIỆN THOẠI:\n"
                    "1. Mở khóa màn hình điện thoại.\n"
                    "2. Tích chọn 'Luôn cho phép từ máy tính này'.\n"
                    "3. Bấm 'Cho phép' / 'OK' / 'Allow'."
                )
                self.root.after(
                    0,
                    lambda: (
                        self.wireless_status_var.set(f"⚠️ Chờ xác nhận RSA trên ĐT ({target})"),
                        messagebox.showwarning("Cần xác nhận trên điện thoại", msg)
                    )
                )

            # 3. Phản hồi từ ADB chứa connected to / already connected
            elif "connected to" in out_lower or "already connected" in out_lower:
                self.root.after(
                    0,
                    lambda: (
                        self.wireless_status_var.set(f"🟢 Đã kết nối IP thành công ({target})"),
                        messagebox.showinfo("Thành công", f"Đã kết nối không dây thành công tới {target}!")
                    )
                )

            # 4. Thất bại thực sự (Không tìm thấy thiết bị và ADB báo không thể kết nối)
            else:
                msg = (
                    f"Không thể kết nối không dây tới {target}.\n\n"
                    f"Chi tiết từ ADB: {output_str}\n\n"
                    "Gợi ý kiểm tra:\n"
                    "1. Đảm bảo Điện thoại và PC kết nối cùng mạng Wi-Fi (hoặc Bluetooth Tethering).\n"
                    "2. Cắm cáp USB và bấm 'Bật ADB Wireless (Port 5555)' trước khi rút cáp.\n"
                    "3. Kiểm tra lại địa chỉ IP điện thoại."
                )
                self.root.after(
                    0,
                    lambda: (
                        self.wireless_status_var.set(f"🔴 Không thể kết nối IP ({target})"),
                        messagebox.showerror("Kết nối thất bại", msg)
                    )
                )

            self.root.after(0, self.check_device)

        threading.Thread(target=_connect, daemon=True).start()

    def disconnect_wireless(self):
        target = self.ip_var.get().strip()
        target_args = [target] if target else []

        def _disconnect():
            self.adb_command(["disconnect"] + target_args, timeout=5)
            self.root.after(
                0,
                lambda: self.wireless_status_var.set("🔴 Trạng thái IP: Đã ngắt kết nối")
            )
            self.root.after(0, self.check_device)

        threading.Thread(target=_disconnect, daemon=True).start()

    def enable_tcpip(self):
        device = self.get_device()
        if not device:
            messagebox.showwarning(
                "Chưa có thiết bị",
                "Hãy cắm cáp USB điện thoại vào máy tính trước để kích hoạt ADB Wireless (TCP Mode)."
            )
            return

        def _tcpip():
            code, out, err = self.adb_command(["-s", device, "tcpip", "5555"], timeout=10)
            output_str = out.decode("utf-8", errors="ignore") + err.decode("utf-8", errors="ignore")

            if code == 0 or "restarting in tcp mode" in output_str.lower():
                msg = (
                    "Đã bật chế độ ADB Wireless (Port 5555) thành công!\n\n"
                    "Bây giờ bạn có thể:\n"
                    "1. Rút cáp USB ra.\n"
                    "2. Nhập IP điện thoại vào ô IP trên màn hình và bấm 'Kết nối IP'."
                )
                self.root.after(
                    0,
                    lambda: (
                        self.wireless_status_var.set("🟡 ADB TCP 5555 đã bật - Sẵn sàng kết nối IP"),
                        messagebox.showinfo("Thành công", msg)
                    )
                )
            else:
                self.root.after(
                    0,
                    lambda: messagebox.showerror("Lỗi TCP Mode", f"Không thể kích hoạt TCP mode:\n{output_str}")
                )

        threading.Thread(target=_tcpip, daemon=True).start()

    def pair_wireless(self):
        pair_target = self.pair_ip_var.get().strip()
        code_val = self.pair_code_var.get().strip()

        if not pair_target or not code_val:
            messagebox.showwarning(
                "Thiếu thông tin",
                "Vui lòng nhập đầy đủ IP:Port Ghép đôi và Mã ghép đôi 6 số."
            )
            return

        def _pair():
            self.wireless_status_var.set(f"⏳ Đang ghép đôi với {pair_target}...")
            self.bottom_status.config(text=f"Đang ghép đôi với {pair_target}...")
            code, out, err = self.adb_command(["pair", pair_target, code_val], timeout=15)
            output_str = out.decode("utf-8", errors="ignore") + err.decode("utf-8", errors="ignore")

            if "successfully paired" in output_str.lower():
                msg = (
                    f"Ghép đôi thành công với {pair_target}!\n\n"
                    "Bây giờ bạn hãy chuyển qua tab 'Kết nối IP (Wi-Fi / Bluetooth)', "
                    "nhập IP & Port kết nối chính và bấm 'Kết nối IP'."
                )
                self.root.after(
                    0,
                    lambda: (
                        self.wireless_status_var.set(f"🟢 Ghép đôi thành công ({pair_target})"),
                        messagebox.showinfo("Thành công", msg)
                    )
                )
            else:
                self.root.after(
                    0,
                    lambda: (
                        self.wireless_status_var.set(f"🔴 Ghép đôi thất bại ({pair_target})"),
                        messagebox.showerror("Ghép đôi thất bại", f"Lỗi ghép đôi:\n{output_str}")
                    )
                )
            self.root.after(0, self.check_device)

        threading.Thread(target=_pair, daemon=True).start()

    def show_help(self):
        help_text = (
            "=== HƯỚNG DẪN KẾT NỐI KHÔNG DÂY (WI-FI & BLUETOOTH) ===\n\n"
            "1. KẾT NỐI QUA WI-FI (ĐIỆN THOẠI VÀ PC CÙNG MẠNG WI-FI):\n"
            "   • Cách 1 (Tất cả phiên bản Android - Khuyên dùng):\n"
            "     - Cắm cáp USB điện thoại vào PC 1 lần.\n"
            "     - Bật 'Gỡ lỗi USB' (USB Debugging) trên điện thoại.\n"
            "     - Bấm nút '📶 Bật ADB Wireless (Port 5555)' trong ứng dụng.\n"
            "     - Rút cáp USB ra.\n"
            "     - Nhập IP Wi-Fi của điện thoại (VD: 192.168.1.50:5555) và bấm '🔗 Kết nối IP'.\n\n"
            "   • Cách 2 (Android 11+ Không cần cáp USB):\n"
            "     - Vào Cài đặt -> Tùy chọn nhà phát triển -> Bật 'Gỡ lỗi không dây' (Wireless debugging).\n"
            "     - Bấm vào 'Gỡ lỗi không dây' -> Chọn 'Ghép đôi bằng mã ghép đôi'.\n"
            "     - Nhập IP:Port ghép đôi và Mã 6 số vào Tab 'Ghép đôi (Android 11+)' rồi bấm 'Ghép đôi'.\n"
            "     - Nhập IP:Port kết nối chính hiển thị bên ngoài và bấm 'Kết nối IP'.\n\n"
            "2. KẾT NỐI QUA BLUETOOTH (BLUETOOTH TETHERING):\n"
            "   - Ghép đôi Bluetooth giữa Điện thoại và Máy tính.\n"
            "   - Trên điện thoại: Vào Cài đặt -> Điểm truy cập cá nhân -> Bật 'Chia sẻ mạng qua Bluetooth' (Bluetooth Tethering).\n"
            "   - Trên PC: Vào Cài đặt Bluetooth -> Kết nối mạng với Điện thoại.\n"
            "   - Nhập địa chỉ IP Bluetooth của điện thoại (thường dạng 192.168.44.x:5555) và bấm 'Kết nối IP'.\n"
        )
        messagebox.showinfo("Hướng dẫn kết nối Wireless ADB", help_text)

    # ============================================================
    # Screenshot
    # ============================================================

    def take_screenshot(self):
        device = self.get_device()

        if not device:
            messagebox.showerror(
                "ADB",
                "Không tìm thấy điện thoại.\n\n"
                "Hãy kiểm tra:\n"
                "1. Gỡ lỗi USB (USB debugging) hoặc kết nối Wi-Fi/Bluetooth IP\n"
                "2. Đảm bảo thiết bị hiển thị trong danh sách chọn\n"
                "3. Bấm nút 'Làm mới' để quét lại"
            )
            return

        self.bottom_status.config(
            text=f"Đang chụp màn hình từ thiết bị [{device}]..."
        )

        threading.Thread(
            target=self._screenshot_thread,
            args=(device,),
            daemon=True
        ).start()

    def _screenshot_thread(self, device):
        try:
            adb_bin = self.get_adb_binary()
            result = subprocess.run(
                [
                    adb_bin,
                    "-s",
                    device,
                    "exec-out",
                    "screencap",
                    "-p"
                ],
                capture_output=True,
                timeout=10
            )

            if result.returncode != 0:
                raise RuntimeError(
                    result.stderr.decode(
                        "utf-8",
                        errors="ignore"
                    )
                )

            image = Image.open(
                io.BytesIO(result.stdout)
            ).convert("RGB")

            self.root.after(
                0,
                lambda: self.display_screenshot(image)
            )

        except Exception as e:
            self.root.after(
                0,
                lambda: messagebox.showerror(
                    "Screenshot lỗi",
                    str(e)
                )
            )

    def display_screenshot(self, image):
        self.original_width, self.original_height = image.size

        # Kích thước vùng canvas hiện tại
        canvas_w = max(
            self.canvas.winfo_width(),
            300
        )

        canvas_h = max(
            self.canvas.winfo_height(),
            300
        )

        # Chừa một ít khoảng trống
        max_w = canvas_w - 20
        max_h = canvas_h - 20

        scale = min(
            max_w / self.original_width,
            max_h / self.original_height,
            1.0
        )

        self.display_width = int(
            self.original_width * scale
        )

        self.display_height = int(
            self.original_height * scale
        )

        if scale != 1:
            display_image = image.resize(
                (
                    self.display_width,
                    self.display_height
                ),
                Image.Resampling.LANCZOS
            )
        else:
            display_image = image

        self.photo = ImageTk.PhotoImage(
            display_image
        )

        self.canvas.delete("all")

        self.canvas.create_image(
            canvas_w // 2,
            canvas_h // 2,
            image=self.photo,
            anchor="center",
            tags="phone_image"
        )

        # Lưu vị trí ảnh trong canvas
        self.image_left = (
            canvas_w - self.display_width
        ) / 2

        self.image_top = (
            canvas_h - self.display_height
        ) / 2

        self.bottom_status.config(
            text=f"Màn hình tĩnh: {self.original_width}x{self.original_height} | Click để thêm điểm, Kéo để di chuyển"
        )
        self.redraw_all_canvas_markers()

    # ============================================================
    # Multi-Point Management & Helpers
    # ============================================================

    def get_selected_point(self):
        if self.selected_point_id is None:
            return None
        return next((p for p in self.points if p.id == self.selected_point_id), None)

    def add_point(self, x, y, delay_ms=50, radius=0, name=""):
        pt = ClickPoint(self.next_point_id, x, y, delay_ms=delay_ms, enabled=True, radius=radius, name=name)
        self.next_point_id += 1
        self.points.append(pt)
        self.selected_point_id = pt.id
        self.update_treeview()
        self.redraw_all_canvas_markers()
        self.bottom_status.config(text=f"Đã thêm {pt.name} tại ({pt.x}, {pt.y})")
        return pt

    def prompt_add_point(self):
        cx = self.original_width // 2 if self.original_width > 0 else 500
        cy = self.original_height // 2 if self.original_height > 0 else 1000
        try:
            delay = int(self.interval_var.get())
        except ValueError:
            delay = 50

        pt = self.add_point(cx, cy, delay_ms=delay)
        PointEditDialog(
            self.root,
            pt,
            on_save=lambda updated_pt: (self.update_point_in_treeview(updated_pt), self.redraw_all_canvas_markers())
        )

    def delete_selected_point(self):
        sel_pt = self.get_selected_point()
        if not sel_pt:
            messagebox.showwarning("Chưa chọn điểm", "Vui lòng chọn 1 điểm trong danh sách để xóa.")
            return

        self.points = [p for p in self.points if p.id != sel_pt.id]
        self.selected_point_id = self.points[-1].id if self.points else None
        self.update_treeview()
        self.redraw_all_canvas_markers()
        self.bottom_status.config(text=f"Đã xóa {sel_pt.name}.")

    def clear_all_points(self):
        if not self.points:
            return
        if messagebox.askyesno("Xác nhận", "Bạn có chắc chắn muốn xóa toàn bộ danh sách điểm click?"):
            self.points.clear()
            self.selected_point_id = None
            self.update_treeview()
            self.redraw_all_canvas_markers()
            self.bottom_status.config(text="Đã xóa tất cả điểm click.")

    def toggle_point_enabled(self):
        sel_pt = self.get_selected_point()
        if not sel_pt:
            messagebox.showwarning("Chưa chọn điểm", "Vui lòng chọn 1 điểm để Bật/Tắt.")
            return

        sel_pt.enabled = not sel_pt.enabled
        self.update_point_in_treeview(sel_pt)
        self.redraw_all_canvas_markers()
        self.bottom_status.config(text=f"Đã {'Bật' if sel_pt.enabled else 'Tắt'} {sel_pt.name}.")

    def move_point_up(self):
        sel_pt = self.get_selected_point()
        if not sel_pt:
            return
        idx = next((i for i, p in enumerate(self.points) if p.id == sel_pt.id), None)
        if idx is not None and idx > 0:
            self.points[idx], self.points[idx - 1] = self.points[idx - 1], self.points[idx]
            self.update_treeview()
            self.redraw_all_canvas_markers()

    def move_point_down(self):
        sel_pt = self.get_selected_point()
        if not sel_pt:
            return
        idx = next((i for i, p in enumerate(self.points) if p.id == sel_pt.id), None)
        if idx is not None and idx < len(self.points) - 1:
            self.points[idx], self.points[idx + 1] = self.points[idx + 1], self.points[idx]
            self.update_treeview()
            self.redraw_all_canvas_markers()

    def edit_selected_point(self):
        sel_pt = self.get_selected_point()
        if not sel_pt:
            messagebox.showwarning("Chưa chọn điểm", "Vui lòng chọn 1 điểm để chỉnh sửa.")
            return
        PointEditDialog(
            self.root,
            sel_pt,
            on_save=lambda updated_pt: (self.update_point_in_treeview(updated_pt), self.redraw_all_canvas_markers())
        )

    # ============================================================
    # Treeview Events & Sync
    # ============================================================

    def update_treeview(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for idx, pt in enumerate(self.points):
            status_str = "🟢 Bật" if pt.enabled else "⚪ Tắt"
            coord_str = f"({pt.x}, {pt.y})"
            item_id = self.tree.insert(
                "", "end",
                iid=str(pt.id),
                values=(
                    idx + 1,
                    status_str,
                    pt.name,
                    coord_str,
                    f"{pt.delay_ms} ms",
                    f"±{pt.radius} px" if pt.radius > 0 else "0 px"
                )
            )
            if pt.id == self.selected_point_id:
                self.tree.selection_set(item_id)

        self.update_status_coord_text()

    def update_point_in_treeview(self, pt):
        if self.tree.exists(str(pt.id)):
            idx = next((i for i, p in enumerate(self.points) if p.id == pt.id), 0)
            status_str = "🟢 Bật" if pt.enabled else "⚪ Tắt"
            coord_str = f"({pt.x}, {pt.y})"
            self.tree.item(
                str(pt.id),
                values=(
                    idx + 1,
                    status_str,
                    pt.name,
                    coord_str,
                    f"{pt.delay_ms} ms",
                    f"±{pt.radius} px" if pt.radius > 0 else "0 px"
                )
            )
        self.update_status_coord_text()

    def refresh_treeview_selection(self):
        if self.selected_point_id and self.tree.exists(str(self.selected_point_id)):
            self.tree.selection_set(str(self.selected_point_id))
        else:
            self.tree.selection_remove(self.tree.selection())
        self.update_status_coord_text()

    def update_status_coord_text(self):
        sel_pt = self.get_selected_point()
        if sel_pt:
            self.coord_var.set(f"Đang chọn: {sel_pt.name} (X={sel_pt.x}, Y={sel_pt.y})")
        elif self.points:
            self.coord_var.set(f"Tổng số: {len(self.points)} điểm")
        else:
            self.coord_var.set("Chưa chọn điểm")

    def on_tree_select(self, event):
        selected = self.tree.selection()
        if selected:
            try:
                pt_id = int(selected[0])
                self.selected_point_id = pt_id
                self.redraw_all_canvas_markers()
                self.update_status_coord_text()
            except ValueError:
                pass

    def on_tree_double_click(self, event):
        sel_pt = self.get_selected_point()
        if sel_pt:
            self.toggle_point_enabled()

    # ============================================================
    # Canvas Markers & Rendering
    # ============================================================

    def redraw_all_canvas_markers(self):
        self.render_points_on_static_canvas()
        self.render_points_on_stream_canvas()

    def render_points_on_static_canvas(self):
        self.canvas.delete("point_marker")
        self.canvas.delete("selected_point")

        if self.display_width <= 0 or self.display_height <= 0 or self.original_width <= 0 or self.original_height <= 0:
            return

        x_ratio = self.display_width / self.original_width
        y_ratio = self.display_height / self.original_height

        for idx, pt in enumerate(self.points):
            c_x = self.image_left + pt.x * x_ratio
            c_y = self.image_top + pt.y * y_ratio

            is_selected = (pt.id == self.selected_point_id)

            if is_selected:
                fill_color = "#ff3333"
                outline_color = "#ffff00"
                text_color = "#ffffff"
                width = 3
                size = 8
            elif pt.enabled:
                fill_color = "#00cc66"
                outline_color = "#ffffff"
                text_color = "#ffffff"
                width = 2
                size = 12
            else:
                fill_color = "#777777"
                outline_color = "#cccccc"
                text_color = "#ffffff"
                width = 1
                size = 11

            if pt.radius > 0:
                rad_disp_x = pt.radius * x_ratio
                rad_disp_y = pt.radius * y_ratio
                self.canvas.create_oval(
                    c_x - rad_disp_x, c_y - rad_disp_y,
                    c_x + rad_disp_x, c_y + rad_disp_y,
                    outline="#ff9900" if is_selected else "#00e5ff",
                    dash=(3, 3),
                    width=1,
                    tags="point_marker"
                )

            self.canvas.create_oval(
                c_x - size, c_y - size, c_x + size, c_y + size,
                fill=fill_color, outline=outline_color, width=width,
                tags="point_marker"
            )

            self.canvas.create_text(
                c_x, c_y,
                text=str(idx + 1),
                fill=text_color,
                font=("Segoe UI", 9, "bold"),
                tags="point_marker"
            )

            label_text = f"{pt.name}" + (f" ({pt.delay_ms}ms)" if pt.delay_ms != 50 else "")
            self.canvas.create_text(
                c_x, c_y + size + 9,
                text=label_text,
                fill="#ffff00" if is_selected else "#ffffff",
                font=("Segoe UI", 8, "bold" if is_selected else "normal"),
                tags="point_marker"
            )

    def render_points_on_stream_canvas(self):
        self.stream_canvas.delete("point_marker")

        if not self.streaming:
            return
        if getattr(self, 'stream_disp_w', 0) <= 0 or getattr(self, 'stream_disp_h', 0) <= 0:
            return
        if getattr(self, 'stream_orig_w', 0) <= 0 or getattr(self, 'stream_orig_h', 0) <= 0:
            return

        x_ratio = self.stream_disp_w / self.stream_orig_w
        y_ratio = self.stream_disp_h / self.stream_orig_h

        for idx, pt in enumerate(self.points):
            c_x = self.stream_img_left + pt.x * x_ratio
            c_y = self.stream_img_top + pt.y * y_ratio

            is_selected = (pt.id == self.selected_point_id)

            if is_selected:
                fill_color = "#ff3333"
                outline_color = "#ffff00"
                text_color = "#ffffff"
                width = 3
                size = 8            
            elif pt.enabled:
                fill_color = "#00cc66"
                outline_color = "#ffffff"
                text_color = "#ffffff"
                width = 2
                size = 12
            else:
                fill_color = "#777777"
                outline_color = "#cccccc"
                text_color = "#ffffff"
                width = 1
                size = 11

            if pt.radius > 0:
                rad_disp_x = pt.radius * x_ratio
                rad_disp_y = pt.radius * y_ratio
                self.stream_canvas.create_oval(
                    c_x - rad_disp_x, c_y - rad_disp_y,
                    c_x + rad_disp_x, c_y + rad_disp_y,
                    outline="#ff9900" if is_selected else "#00e5ff",
                    dash=(3, 3),
                    width=1,
                    tags="point_marker"
                )

            self.stream_canvas.create_oval(
                c_x - size, c_y - size, c_x + size, c_y + size,
                fill=fill_color, outline=outline_color, width=width,
                tags="point_marker"
            )

            self.stream_canvas.create_text(
                c_x, c_y,
                text=str(idx + 1),
                fill=text_color,
                font=("Segoe UI", 9, "bold"),
                tags="point_marker"
            )

            self.stream_canvas.create_text(
                c_x, c_y + size + 9,
                text=pt.name,
                fill="#ffff00" if is_selected else "#ffffff",
                font=("Segoe UI", 8, "bold" if is_selected else "normal"),
                tags="point_marker"
            )

    # ============================================================
    # Canvas Mouse Event Handlers (Click, Drag, Move)
    # ============================================================

    def find_point_near_canvas(self, event_x, event_y, is_stream=False):
        if is_stream:
            disp_w = getattr(self, 'stream_disp_w', 0)
            disp_h = getattr(self, 'stream_disp_h', 0)
            img_left = getattr(self, 'stream_img_left', 0)
            img_top = getattr(self, 'stream_img_top', 0)
            orig_w = getattr(self, 'stream_orig_w', 0)
            orig_h = getattr(self, 'stream_orig_h', 0)
        else:
            disp_w = getattr(self, 'display_width', 0)
            disp_h = getattr(self, 'display_height', 0)
            img_left = getattr(self, 'image_left', 0)
            img_top = getattr(self, 'image_top', 0)
            orig_w = getattr(self, 'original_width', 0)
            orig_h = getattr(self, 'original_height', 0)

        if disp_w <= 0 or disp_h <= 0 or orig_w <= 0 or orig_h <= 0:
            return None

        x_ratio = disp_w / orig_w
        y_ratio = disp_h / orig_h

        for pt in reversed(self.points):
            cx = img_left + pt.x * x_ratio
            cy = img_top + pt.y * y_ratio
            dist = math.hypot(event_x - cx, event_y - cy)
            if dist <= 18:
                return pt

        return None

    def on_canvas_press(self, event):
        if self.display_width <= 0 or self.display_height <= 0:
            return

        disp_x = event.x - self.image_left
        disp_y = event.y - self.image_top

        if disp_x < 0 or disp_y < 0 or disp_x > self.display_width or disp_y > self.display_height:
            return

        pt = self.find_point_near_canvas(event.x, event.y, is_stream=False)
        if pt:
            self.selected_point_id = pt.id
            self.dragging_point = pt
            self.is_dragging = True
            self.refresh_treeview_selection()
            self.redraw_all_canvas_markers()
        else:
            android_x = int((disp_x / self.display_width) * self.original_width)
            android_y = int((disp_y / self.display_height) * self.original_height)

            try:
                default_delay = int(self.interval_var.get())
            except ValueError:
                default_delay = 50

            self.add_point(android_x, android_y, delay_ms=default_delay)

    def on_canvas_drag(self, event):
        if not self.dragging_point or not self.is_dragging:
            return
        if self.display_width <= 0 or self.display_height <= 0:
            return

        disp_x = max(0, min(self.display_width, event.x - self.image_left))
        disp_y = max(0, min(self.display_height, event.y - self.image_top))

        android_x = int((disp_x / self.display_width) * self.original_width)
        android_y = int((disp_y / self.display_height) * self.original_height)

        self.dragging_point.x = android_x
        self.dragging_point.y = android_y

        self.update_point_in_treeview(self.dragging_point)
        self.redraw_all_canvas_markers()

    def on_canvas_release(self, event):
        if self.dragging_point:
            self.dragging_point = None
            self.is_dragging = False
            self.update_treeview()
            self.redraw_all_canvas_markers()

    def on_stream_canvas_press(self, event):
        if getattr(self, 'stream_disp_w', 0) <= 0 or getattr(self, 'stream_disp_h', 0) <= 0:
            return

        disp_x = event.x - self.stream_img_left
        disp_y = event.y - self.stream_img_top

        if disp_x < 0 or disp_y < 0 or disp_x > self.stream_disp_w or disp_y > self.stream_disp_h:
            return

        pt = self.find_point_near_canvas(event.x, event.y, is_stream=True)
        if pt:
            self.selected_point_id = pt.id
            self.dragging_point = pt
            self.is_dragging = True
            self.refresh_treeview_selection()
            self.redraw_all_canvas_markers()
        else:
            android_x = int((disp_x / self.stream_disp_w) * self.stream_orig_w)
            android_y = int((disp_y / self.stream_disp_h) * self.stream_orig_h)

            try:
                default_delay = int(self.interval_var.get())
            except ValueError:
                default_delay = 50

            self.add_point(android_x, android_y, delay_ms=default_delay)

    def on_stream_canvas_drag(self, event):
        if not self.dragging_point or not self.is_dragging:
            return
        if self.stream_disp_w <= 0 or self.stream_disp_h <= 0:
            return

        disp_x = max(0, min(self.stream_disp_w, event.x - self.stream_img_left))
        disp_y = max(0, min(self.stream_disp_h, event.y - self.stream_img_top))

        android_x = int((disp_x / self.stream_disp_w) * self.stream_orig_w)
        android_y = int((disp_y / self.stream_disp_h) * self.stream_orig_h)

        self.dragging_point.x = android_x
        self.dragging_point.y = android_y

        self.update_point_in_treeview(self.dragging_point)
        self.redraw_all_canvas_markers()

    def on_stream_canvas_release(self, event):
        if self.dragging_point:
            self.dragging_point = None
            self.is_dragging = False
            self.update_treeview()
            self.redraw_all_canvas_markers()

    # ============================================================
    # Persistent ADB shell
    # ============================================================

    def open_adb_shell(self):
        device = self.get_device()

        if not device:
            raise RuntimeError(
                "Không tìm thấy điện thoại."
            )

        if (
            self.adb_shell is not None
            and self.adb_shell.poll() is None
        ):
            return

        adb_bin = self.get_adb_binary()
        self.adb_shell = subprocess.Popen(
            [
                adb_bin,
                "-s",
                device,
                "shell"
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1
        )

    def close_adb_shell(self):
        if self.adb_shell is None:
            return

        try:
            if self.adb_shell.stdin:
                self.adb_shell.stdin.close()
        except Exception:
            pass

        try:
            self.adb_shell.terminate()
            self.adb_shell.wait(timeout=0.2)
        except Exception:
            try:
                self.adb_shell.kill()
            except Exception:
                pass

        self.adb_shell = None

    def send_tap(self, x, y):
        """
        Gửi tap qua phiên adb shell đang mở.
        """
        if not self.running:
            return

        if (
            self.adb_shell is None
            or self.adb_shell.poll() is not None
        ):
            self.open_adb_shell()

        shell = self.adb_shell
        if shell and shell.stdin:
            command = f"input tap {x} {y}\n"
            shell.stdin.write(command)
            shell.stdin.flush()

    # ============================================================
    # Click loop
    # ============================================================

    def start_clicking(self):
        if self.running:
            return

        enabled_points = [p for p in self.points if p.enabled]
        if not enabled_points:
            messagebox.showwarning(
                "Chưa có điểm click",
                "Chưa có điểm click nào được bật!\n\n"
                "Hãy click vào hình chụp màn hình hoặc Bật Live Stream "
                "để tạo điểm click và đảm bảo điểm đó đang Bật."
            )
            return

        try:
            self.open_adb_shell()
        except Exception as e:
            messagebox.showerror("ADB", str(e))
            return

        self.running = True
        self.start_button.config(state="disabled")
        self.click_count_var.set("0")

        device = self.get_device() or "Device"
        mode_str = "Theo thứ tự" if self.click_mode_var.get() == "sequential" else "Ngẫu nhiên"
        self.bottom_status.config(
            text=f"Đang click {len(enabled_points)} điểm trên [{device}] ({mode_str})..."
        )

        threading.Thread(
            target=self._click_loop,
            daemon=True
        ).start()

    def _click_loop(self):
        count = 0
        last_gui_update = time.perf_counter()
        seq_index = 0

        while self.running:
            try:
                enabled_points = [p for p in self.points if p.enabled]
                if not enabled_points:
                    break

                mode = self.click_mode_var.get()
                if mode == "random":
                    pt = random.choice(enabled_points)
                else:
                    pt = enabled_points[seq_index % len(enabled_points)]
                    seq_index += 1

                # Calculate target coords with random radius offset
                if pt.radius > 0:
                    angle = random.uniform(0, 2 * math.pi)
                    r = random.uniform(0, pt.radius)
                    dx = int(r * math.cos(angle))
                    dy = int(r * math.sin(angle))
                    target_x = pt.x + dx
                    target_y = pt.y + dy
                    if self.original_width > 0:
                        target_x = max(0, min(self.original_width, target_x))
                    if self.original_height > 0:
                        target_y = max(0, min(self.original_height, target_y))
                else:
                    target_x = pt.x
                    target_y = pt.y

                self.send_tap(target_x, target_y)
                count += 1

                now = time.perf_counter()
                if now - last_gui_update >= 0.1:
                    last_gui_update = now
                    current_count = count
                    self.root.after(
                        0,
                        lambda c=current_count: self.click_count_var.set(str(c))
                    )

                delay_ms = pt.delay_ms if pt.delay_ms > 0 else 50
                try:
                    default_global = float(self.interval_var.get())
                    if default_global >= 0 and pt.delay_ms == 50:
                        delay_ms = default_global
                except ValueError:
                    pass

                sleep_sec = max(0.0, delay_ms) / 1000.0
                sleep_end = time.perf_counter() + sleep_sec
                while self.running and time.perf_counter() < sleep_end:
                    time.sleep(min(0.01, sleep_end - time.perf_counter()))

            except Exception as e:
                if self.running:
                    self.root.after(
                        0,
                        lambda err=str(e): self.handle_click_error(err)
                    )
                break

        final_count = count
        self.root.after(
            0,
            lambda: self.click_count_var.set(str(final_count))
        )
        self.root.after(
            0,
            self.clicking_finished
        )

    def handle_click_error(self, error):
        self.running = False
        self.close_adb_shell()

        messagebox.showerror(
            "Click lỗi",
            error
        )

    def stop_clicking(self):
        self.running = False
        self.close_adb_shell()

        self.bottom_status.config(
            text="Đang dừng..."
        )

    def clicking_finished(self):
        self.start_button.config(
            state="normal"
        )

        self.bottom_status.config(
            text="Đã dừng."
        )

    # ============================================================
    # Close
    # ============================================================

    def on_close(self):
        self.streaming = False
        self.running = False
        self.close_adb_shell()
        self.root.destroy()


def main():
    root = tk.Tk()

    # Windows DPI
    try:
        root.tk.call(
            "tk",
            "scaling",
            1.0
        )
    except Exception:
        pass

    app = TikTokClicker(root)

    root.mainloop()


if __name__ == "__main__":
    main()