import os
import shutil
import customtkinter as ctk
from PIL import Image, ImageTk, ImageFilter, ExifTags

# ==========================================
# ⚙️ USER CONFIGURATION
# ==========================================

IMAGE_FOLDER = "images"

# You can add keys 1-9 here
SORT_MAP = {
    "1": "Keep",
    "2": "Maybe",
    "3": "Family",
    "4": "Work",
}

FAVORITE_FOLDER = "Favorites"
TRASH_FOLDER = "Trash"
PROGRESS_FILE = "progress.txt"

# ==========================================

class UniversalSorter(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Setup
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")
        self.title("Universal Photo Sorter")
        self.geometry("1300x850") 
        self.minsize(900, 600)
        
        self.check_folders()
        self.image_list = sorted([f for f in os.listdir(IMAGE_FOLDER) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tiff'))])
        
        if not self.image_list:
            print(f"No images found in '{IMAGE_FOLDER}' folder.")
            self.destroy()
            return

        self.index = self.load_progress()
        self.is_playing = True
        self.slide_interval = 3.0
        self.timer_id = None
        self.show_info = False 
        self.history = [] 

        # Zoom/Pan Variables
        self.zoom_level = 1.0
        self.pan_x = 0; self.pan_y = 0; self.drag_start = None 
        self.current_pil_image = None; self.loaded_index = -1

        # Grid Layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1) 
        self.grid_rowconfigure(1, weight=0)

        # 1. Canvas
        self.canvas = ctk.CTkCanvas(self, bg="#1a1a1a", highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")

        # 2. Control Deck
        self.controls = ctk.CTkFrame(self, corner_radius=25, height=80, fg_color=("#EBEBEB", "#1f1f1f"))
        self.controls.grid(row=1, column=0, sticky="ew", padx=30, pady=(20, 30))
        
        self.create_controls()
        self.bind_keys()
        
        self.focus_force() 
        self.show_image()
        self.schedule_slide()

    def check_folders(self):
        folders = [FAVORITE_FOLDER, TRASH_FOLDER] + list(SORT_MAP.values())
        for f in folders:
            if not os.path.exists(f): os.makedirs(f)

    def bind_keys(self):
        self.bind("<Right>", lambda e: self.next_image(manual=True))
        self.bind("<Left>", lambda e: self.prev_image(manual=True))
        self.bind("<space>", self.toggle_play)
        self.bind("f", self.save_favorite)
        self.bind("r", self.reset_progress)
        self.bind("i", self.toggle_info) 
        self.bind("<Delete>", self.move_to_trash)
        self.bind("z", self.undo_action)
        
        # Mouse
        self.canvas.bind("<MouseWheel>", self.on_zoom)
        self.canvas.bind("<Button-4>", lambda e: self.on_zoom(e, direction=1)) 
        self.canvas.bind("<Button-5>", lambda e: self.on_zoom(e, direction=-1)) 
        self.canvas.bind("<ButtonPress-1>", self.on_drag_start) 
        self.canvas.bind("<B1-Motion>", self.on_drag_motion)    
        
        # Dynamic Keys (1-9)
        for key, folder in SORT_MAP.items():
            self.bind(key, lambda e, f=folder: self.sort_image(f))
            self.bind(f"<KP_{key}>", lambda e, f=folder: self.sort_image(f))

    def create_controls(self):
        self.controls.grid_columnconfigure((0,1,2,3,4,5,6,7,8,9), weight=1)
        opts = {"fg_color": "transparent", "border_width": 2, "border_color": "#444", "corner_radius": 15, "width": 45, "height": 45, "font": ("Arial", 18)}
        
        self.counter_label = ctk.CTkLabel(self.controls, text="0/0", font=("Consolas", 12))
        self.counter_label.grid(row=0, column=0, padx=5)

        ctk.CTkButton(self.controls, text="↶", command=self.undo_action, **opts).grid(row=0, column=1)
        ctk.CTkButton(self.controls, text="🗑", hover_color="#800", command=self.move_to_trash, **opts).grid(row=0, column=2)
        ctk.CTkButton(self.controls, text="ℹ", command=self.toggle_info, **opts).grid(row=0, column=3)

        ctk.CTkButton(self.controls, text="◀", command=lambda: self.prev_image(manual=True), **opts).grid(row=0, column=4)
        self.btn_play = ctk.CTkButton(self.controls, text="⏸", fg_color="#1f6aa5", width=55, height=55, corner_radius=28, font=("Arial", 22), command=self.toggle_play)
        self.btn_play.grid(row=0, column=5)
        ctk.CTkButton(self.controls, text="▶", command=lambda: self.next_image(manual=True), **opts).grid(row=0, column=6)

        ctk.CTkButton(self.controls, text="❤", hover_color="#C15", command=self.save_favorite, **opts).grid(row=0, column=7)
        ctk.CTkButton(self.controls, text="↺", command=self.reset_progress, **opts).grid(row=0, column=8)

        # Removed the Entry Box here

        self.slider = ctk.CTkSlider(self.controls, from_=1, to=10, number_of_steps=9, width=100, command=self.update_speed)
        self.slider.set(3)
        self.slider.grid(row=0, column=9, padx=10)
        
        keys = "  ".join([f"[{k}] {v}" for k, v in SORT_MAP.items()])
        self.legend_label = ctk.CTkLabel(self, text=f"Keys: {keys}", text_color="#888", font=("Arial", 11))
        self.legend_label.place(relx=0.5, rely=0.97, anchor="center")

    # --- MISSING FUNCTIONS ---

    def pause(self):
        """Stops the auto-slideshow."""
        self.is_playing = False
        self.btn_play.configure(text="▶", fg_color="transparent", border_width=2, border_color="#1f6aa5")
        if self.timer_id:
            self.after_cancel(self.timer_id)
            self.timer_id = None

    def reset_progress(self, event=None):
        """Resets view to the first image."""
        self.index = 0
        self.loaded_index = -1
        self.show_image()
        self.pause()
        self.show_hud("↺ RESET")

    # --- CORE LOGIC ---

    def sort_image(self, target_folder):
        if not self.image_list: return
        self.pause()
        
        fname = self.image_list[self.index]
        src = os.path.join(IMAGE_FOLDER, fname)
        dst = os.path.join(target_folder, fname)
        idx = self.index
        
        try:
            shutil.move(src, dst)
            self.history.append({"action": "move", "file": fname, "src": src, "dst": dst, "idx": idx})
            self.show_hud(f"➦ {target_folder}")
            del self.image_list[self.index]
            if self.index >= len(self.image_list): self.index = 0
            self.loaded_index = -1
            self.show_image()
        except Exception as e:
            self.show_hud(f"❌ Error: {str(e)[:15]}")

    def move_to_trash(self, event=None):
        if not self.image_list: return
        self.pause()
        fname = self.image_list[self.index]
        src = os.path.join(IMAGE_FOLDER, fname)
        dst = os.path.join(TRASH_FOLDER, fname)
        idx = self.index
        try:
            shutil.move(src, dst)
            self.history.append({"action": "move", "file": fname, "src": src, "dst": dst, "idx": idx})
            del self.image_list[self.index]
            if self.index >= len(self.image_list): self.index = 0
            self.loaded_index = -1
            self.show_hud("🗑 Trash")
            self.show_image()
        except: pass

    def undo_action(self, event=None):
        if not self.history: return self.show_hud("Nothing to Undo")
        self.pause()
        last = self.history.pop()
        try:
            if last["action"] == "move":
                if os.path.exists(last["dst"]):
                    shutil.move(last["dst"], last["src"])
                    self.image_list.insert(last["idx"], last["file"])
                    self.index = last["idx"]
                    self.loaded_index = -1
                    self.show_image()
                    self.show_hud("↶ UNDO")
            elif last["action"] == "copy":
                if os.path.exists(last["dst"]):
                    os.remove(last["dst"])
                    self.show_hud("↶ UN-LIKE")
        except: self.show_hud("❌ Undo Failed")

    def save_favorite(self, event=None):
        if not self.image_list: return
        src = os.path.join(IMAGE_FOLDER, self.image_list[self.index])
        dst = os.path.join(FAVORITE_FOLDER, self.image_list[self.index])
        try:
            shutil.copy2(src, dst)
            self.history.append({"action": "copy", "dst": dst})
            self.show_hud("❤ Liked")
        except: pass

    # --- VISUALS ---
    def on_zoom(self, event, direction=None):
        if not self.image_list: return
        self.pause()
        factor = 1.1 if (direction == 1 or event.delta > 0) else 0.9
        self.zoom_level *= factor
        if self.zoom_level < 1.0: self.zoom_level = 1.0; self.pan_x = 0; self.pan_y = 0
        self.show_image()

    def on_drag_start(self, event): self.drag_start = (event.x, event.y)
    def on_drag_motion(self, event):
        if self.zoom_level <= 1.01 or not self.drag_start: return
        dx, dy = event.x - self.drag_start[0], event.y - self.drag_start[1]
        self.pan_x -= dx * (1.5/self.zoom_level); self.pan_y -= dy * (1.5/self.zoom_level)
        self.drag_start = (event.x, event.y); self.show_image()

    def show_image(self):
        try:
            if not self.image_list:
                self.canvas.delete("all")
                self.canvas.create_text(400, 300, text="All Done!", fill="white", font=("Arial", 30))
                return

            w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
            if w < 100: w, h = 1200, 800

            if self.index != self.loaded_index:
                try:
                    with Image.open(os.path.join(IMAGE_FOLDER, self.image_list[self.index])) as img:
                        self.current_pil_image = img.copy(); self.current_pil_image.load()
                except: self.current_pil_image = Image.new("RGB", (w, h), "gray")
                self.loaded_index = self.index; self.zoom_level = 1.0; self.pan_x = 0; self.pan_y = 0
            
            orig = self.current_pil_image
            if self.zoom_level > 1.01:
                iw, ih = orig.size
                vw, vh = iw/self.zoom_level, ih/self.zoom_level
                scale = max(iw, ih)/1000
                cx, cy = (iw/2) + (self.pan_x*scale), (ih/2) + (self.pan_y*scale)
                crop = orig.crop((cx-vw/2, cy-vh/2, cx+vw/2, cy+vh/2))
                final = crop.resize((w, h), Image.Resampling.BILINEAR)
                self.photo = ImageTk.PhotoImage(final)
                self.canvas.delete("all"); self.canvas.create_image(0,0, image=self.photo, anchor="nw")
                self.canvas.create_text(w-50, 30, text=f"x{self.zoom_level:.1f}", fill="#FF0", font=("Consolas", 14, "bold"), anchor="ne")
            else:
                self.canvas.delete("all")
                bg = orig.resize((w, h), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(30)).point(lambda p: p*0.5)
                self.bg_ph = ImageTk.PhotoImage(bg)
                self.canvas.create_image(w//2, h//2, image=self.bg_ph, anchor="center")
                
                ratio = min(w/orig.width, h/orig.height)
                nw, nh = int(orig.width*ratio*0.95), int(orig.height*ratio*0.95)
                fg = orig.resize((nw, nh), Image.Resampling.LANCZOS)
                self.fg_ph = ImageTk.PhotoImage(fg)
                self.canvas.create_rectangle(w//2-nw//2+10, h//2-nh//2+10, w//2+nw//2+10, h//2+nh//2+10, fill="#111", outline="")
                self.canvas.create_image(w//2, h//2, image=self.fg_ph, anchor="center")

            if self.show_info: self.canvas.create_text(20, 20, text=self.get_exif_data(orig), fill="white", anchor="nw", font=("Consolas", 12))
            self.counter_label.configure(text=f"{self.index+1}/{len(self.image_list)}")
        except Exception as e: print(e)

    def load_progress(self):
        if os.path.exists(PROGRESS_FILE):
            try: return min(int(open(PROGRESS_FILE).read().strip()), len(self.image_list)-1)
            except: pass
        return 0
    
    def get_exif_data(self, img):
        try: return f"{img._getexif()[272]}\n{img._getexif()[306]}" if img._getexif() else "No Data"
        except: return "No Data"

    def toggle_info(self, e=None): self.show_info = not self.show_info; self.show_image()
    def toggle_play(self, e=None): 
        self.is_playing = not self.is_playing
        self.btn_play.configure(text="⏸" if self.is_playing else "▶", fg_color="#1f6aa5" if self.is_playing else "transparent")
        if self.is_playing: self.schedule_slide()
        else: self.after_cancel(self.timer_id) if self.timer_id else None

    def next_image(self, manual=False):
        if not self.image_list: return
        if manual: self.pause()
        self.index = (self.index + 1) % len(self.image_list)
        self.show_image()

    def prev_image(self, manual=False):
        if not self.image_list: return
        if manual: self.pause()
        self.index = (self.index - 1) % len(self.image_list)
        self.show_image()

    def schedule_slide(self):
        if self.is_playing and self.image_list:
            self.next_image()
            self.timer_id = self.after(int(self.slide_interval * 1000), self.schedule_slide)
    
    def update_speed(self, val): self.slide_interval = val
    def resize_event(self, e): 
        if hasattr(self, 'rt') and self.rt: self.after_cancel(self.rt)
        self.rt = self.after(100, self.show_image)
    def on_exit(self): open(PROGRESS_FILE, "w").write(str(self.index)); self.destroy()
    def show_hud(self, t): 
        h = self.canvas.create_text(self.canvas.winfo_width()//2, self.canvas.winfo_height()-100, text=t, fill="white", font=("Arial", 24, "bold"))
        self.after(1000, lambda: self.canvas.delete(h))

if __name__ == "__main__":
    app = UniversalSorter()
    app.mainloop()