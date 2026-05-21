import customtkinter as ctk
import pygame
import os
import random
import shutil
import json
from PIL import Image, ImageDraw
import ctypes
from tkinter import filedialog, messagebox, simpledialog, Menu

class StudioXL(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- TASKBAR ICON SECURITY ---
        try:
            myappid = 'studioxl.audioplayer.v1'
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
        except:
            pass

        # --- 1. WINDOW CONFIGURATION ---
        self.title("StudioXL")
        self.is_cinema_mode = False
        self.geometry("1280x720")
        self.state('zoomed')
        
        self.bind("<F11>", self.toggle_cinema_mode)
        self.bind("<Escape>", self.exit_cinema_mode)
        
        try:
            self.iconbitmap("logo.ico")
        except:
            pass
            
        ctk.set_appearance_mode("dark")
        pygame.mixer.init()

        # --- 2. VARIABLES & DIRECTORIES ---
        self.music_dir = "songs"
        self.json_path = "playlists.json"
        
        if not os.path.exists(self.music_dir): 
            os.makedirs(self.music_dir)
            
        self.all_tracks = {}      
        self.playlists_db = {}    
        self.current_playlist_name = "Library" 
        
        self.playlist = []        
        self.shuffle_queue = []   
        self.shuffle_index = 0    
        self.current_index = 0    
        self.is_looping = False
        self.is_shuffling = False
        self.sidebar_is_open = True
        self.bg_sidebar = "#0a0a0a"
        
        self.menu_timer = None
        self.inactivity_delay = 5000  
        self.sidebar_width = 300  

        self.load_playlists_json()

        # --- 3. GLOBAL LAYOUT ---
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, minsize=200, weight=0)
        self.grid_columnconfigure(1, weight=0)
        self.grid_columnconfigure(2, weight=1)

        # SIDEBAR
        self.sidebar = ctk.CTkFrame(self, width=self.sidebar_width, corner_radius=0, fg_color=self.bg_sidebar)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        # SPLITTER (RESIZER)
        self.splitter = ctk.CTkFrame(self, width=6, corner_radius=0, fg_color="#1a1a1a", cursor="size_we")
        self.splitter.grid(row=0, column=1, sticky="nsew")
        
        self.splitter.bind("<B1-Motion>", self.on_sidebar_resize)
        self.splitter.bind("<ButtonRelease-1>", self.on_sidebar_release)

        # TITLE LOGO
        self.title_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.title_frame.pack(pady=(30, 10))

        self.title_part1 = ctk.CTkLabel(self.title_frame, text="STUDIO ", font=("Impact", 28), text_color="#dcdde1")
        self.title_part1.pack(side="left")

        self.title_part2 = ctk.CTkLabel(self.title_frame, text="XL", font=("Impact", 28), text_color="#a29bfe")
        self.title_part2.pack(side="left")
        
        # PLAYLISTS UI SELECTOR
        self.playlist_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.playlist_frame.pack(fill="x", padx=20, pady=(0, 15))
        
        self.playlist_selector = ctk.CTkOptionMenu(
            self.playlist_frame,
            values=self.get_selector_values(),
            command=self.on_playlist_changed,
            fg_color="#1b1b3a",
            button_color="#1b1b3a",
            button_hover_color="#2b2b5a",
            font=("Poppins", 12)
        )
        self.playlist_selector.set(self.current_playlist_name)
        self.playlist_selector.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        self.btn_new_playlist = ctk.CTkButton(
            self.playlist_frame, text="＋", width=35, height=30,
            fg_color="#1b1b3a", hover_color="#a29bfe",
            font=("Poppins", 14, "bold"), command=self.create_new_playlist
        )
        self.btn_new_playlist.pack(side="right")
        
        # IMPORT BUTTON
        self.btn_trigger_import = ctk.CTkButton(
            self.sidebar, 
            text="➕  IMPORT A TRACK", 
            font=("Poppins", 13, "bold"),
            fg_color="#1b1b3a", 
            hover_color="#a29bfe",
            text_color="white",
            height=40,
            corner_radius=8,
            command=self.browse_mp3_file
        )
        self.btn_trigger_import.pack(fill="x", padx=20, pady=(0, 15))
        
        # TRACKS SCROLL LIST
        self.scroll_frame = ctk.CTkScrollableFrame(
            self.sidebar, 
            fg_color="transparent",
            scrollbar_button_color=self.bg_sidebar,
            scrollbar_button_hover_color=self.bg_sidebar
        )
        self.scroll_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        # PLAYER VIEW AREA
        self.player_area = ctk.CTkFrame(self, fg_color="#050510", corner_radius=0)
        self.player_area.grid(row=0, column=2, sticky="nsew")
        self.player_area.grid_columnconfigure(0, weight=1)
        self.player_area.grid_rowconfigure(0, weight=1)

        # TOGGLE SIDEBAR BUTTON (☰)
        self.toggle_btn = ctk.CTkButton(self.player_area, text="☰", width=45, height=45, corner_radius=10,
                                        fg_color="#1b1b3a", hover_color="#a29bfe", font=("Arial", 16, "bold"), command=self.toggle_menu)
        self.toggle_btn.place(x=20, y=20)

        self.bind("<Motion>", self.on_mouse_move)

        # UI MAIN MAIN STACK
        self.ui_stack = ctk.CTkFrame(self.player_area, fg_color="transparent")
        self.ui_stack.grid(row=0, column=0, sticky="ew")

        self.cover_label = ctk.CTkLabel(self.ui_stack, text="")
        self.cover_label.pack(pady=20)

        self.title_label = ctk.CTkLabel(self.ui_stack, text="StudioXL", font=("Poppins", 42, "bold"))
        self.title_label.pack()
        
        self.artist_label = ctk.CTkLabel(self.ui_stack, text="Ready", text_color="#a29bfe", font=("Poppins", 20))
        self.artist_label.pack(pady=(5, 30))

        # PLAYER BACKBACK / PLAY / NEXT CONTROLS
        self.controls_row = ctk.CTkFrame(self.ui_stack, fg_color="transparent")
        self.controls_row.pack(pady=20)

        self.shuffle_btn = ctk.CTkButton(self.controls_row, text="🔀", width=40, height=40, 
                                         fg_color="transparent", text_color="gray", font=("Arial", 18),
                                         command=self.toggle_shuffle)
        self.shuffle_btn.pack(side="left", padx=15)

        self.prev_btn = ctk.CTkButton(self.controls_row, text="⏮", width=50, height=50, 
                                      fg_color="transparent", font=("Arial", 28), command=self.prev_track)
        self.prev_btn.pack(side="left", padx=15)

        self.play_btn = ctk.CTkButton(self.controls_row, text="▶", width=90, height=90, 
                                      corner_radius=45, fg_color="white", text_color="black", 
                                      font=("Arial", 40, "bold"), command=self.toggle_play)
        self.play_btn.pack(side="left", padx=20)

        self.next_btn = ctk.CTkButton(self.controls_row, text="⏭", width=50, height=50, 
                                      fg_color="transparent", font=("Arial", 28), command=self.next_track)
        self.next_btn.pack(side="left", padx=15)

        self.loop_btn = ctk.CTkButton(self.controls_row, text="🔁", width=40, height=40, 
                                      fg_color="transparent", text_color="gray", font=("Arial", 18),
                                      command=self.toggle_loop)
        self.loop_btn.pack(side="left", padx=15)

        self.scan_songs_folder()
        self.build_current_playlist()
        self.refresh_sidebar()
        self.check_music_end()
        self.reset_menu_timer()

    # --- PLAYLIST DATABASE LOGIC ---
    def load_playlists_json(self):
        if os.path.exists(self.json_path):
            try:
                with open(self.json_path, 'r', encoding='utf-8') as f:
                    self.playlists_db = json.load(f)
            except:
                self.playlists_db = {}
        else:
            self.playlists_db = {}

    def save_playlists_json(self):
        try:
            with open(self.json_path, 'w', encoding='utf-8') as f:
                json.dump(self.playlists_db, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print("JSON Error:", e)

    def get_selector_values(self):
        return ["Library"] + list(self.playlists_db.keys())

    def create_new_playlist(self):
        name = simpledialog.askstring("New Playlist", "Playlist name:", parent=self)
        if name:
            name_clean = name.strip()
            if name_clean == "Library":
                messagebox.showwarning("Error", "Reserved name.")
                return
            if name_clean and name_clean not in self.playlists_db:
                self.playlists_db[name_clean] = []
                self.save_playlists_json()
                self.playlist_selector.configure(values=self.get_selector_values())
                self.playlist_selector.set(name_clean)
                self.on_playlist_changed(name_clean)
            elif name_clean in self.playlists_db:
                messagebox.showwarning("Error", "Already exists.")

    def on_playlist_changed(self, choice):
        self.current_playlist_name = choice
        self.build_current_playlist()
        self.refresh_sidebar()

    # --- SIDEBAR DYNAMIC RESIZING ---
    def on_sidebar_resize(self, event):
        new_width = event.x_root - self.winfo_rootx()
        if 200 <= new_width <= 500:
            self.sidebar_width = new_width
            self.grid_columnconfigure(0, minsize=self.sidebar_width)
            self.sidebar.configure(width=self.sidebar_width)
            self.update_sidebar_text_only()

    def on_sidebar_release(self, event):
        self.grid_columnconfigure(0, minsize=self.sidebar_width)
        self.sidebar.configure(width=self.sidebar_width)
        self.update_idletasks()
        self.refresh_sidebar()

    def scan_songs_folder(self):
        self.all_tracks = {}
        if os.path.exists(self.music_dir):
            for folder in os.listdir(self.music_dir):
                path = os.path.join(self.music_dir, folder)
                if os.path.isdir(path):
                    audio = os.path.normpath(os.path.join(path, "audio.mp3"))
                    cover = os.path.normpath(os.path.join(path, "cover.jpg"))
                    
                    if os.path.exists(audio):
                        folder_clean = folder.replace("_", " ")
                        if " - " in folder_clean:
                            parts = folder_clean.split(" - ", 1)
                            artiste = parts[0].strip()
                            titre = parts[1].strip()
                        else:
                            artiste = "Unknown Artist"
                            titre = folder_clean

                        self.all_tracks[folder] = {
                            "folder_id": folder,
                            "titre": titre,
                            "artiste": artiste,
                            "audio": audio,
                            "cover": cover if os.path.exists(cover) else ""
                        }

    def build_current_playlist(self):
        self.playlist = []
        if self.current_playlist_name == "Library":
            self.playlist = list(self.all_tracks.values())
        else:
            folder_ids = self.playlists_db.get(self.current_playlist_name, [])
            for fid in folder_ids:
                if fid in self.all_tracks:
                    self.playlist.append(self.all_tracks[fid])

    def refresh_sidebar(self):
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
            
        for i, track in enumerate(self.playlist):
            row_frame = ctk.CTkFrame(self.scroll_frame, fg_color="transparent", height=55)
            row_frame.pack(fill="x", pady=4)
            row_frame.pack_propagate(False)
            
            btn = ctk.CTkButton(
                row_frame, text="", fg_color="transparent", 
                anchor="w", height=55, font=("Poppins", 15), 
                command=lambda idx=i: self.click_sidebar_track(idx)
            )
            btn.full_track_text = f"{track['titre']} - {track['artiste']}" if track['artiste'] != "Unknown Artist" else track['titre']
            btn.pack(side="left", fill="both", expand=True)
            
            opt_btn = ctk.CTkButton(
                row_frame, text="⋮", width=35, height=55, 
                fg_color="transparent", hover_color="#1b1b3a",
                font=("Arial", 18, "bold"), text_color="gray",
                command=lambda b=btn, fid=track['folder_id']: self.show_dropdown_menu_from_button(b, fid)
            )
            opt_btn.pack(side="right", padx=(0, 5))
            
        self.update_sidebar_text_only()

    def update_sidebar_text_only(self):
        max_chars = int((self.sidebar_width - 50) / 11)
        if max_chars < 10: max_chars = 10
        for row in self.scroll_frame.winfo_children():
            for child in row.winfo_children():
                if hasattr(child, 'full_track_text'):
                    text = child.full_track_text
                    if len(text) > max_chars:
                        child.configure(text=f"  {text[:max_chars-3]}...")
                    else:
                        child.configure(text=f"  {text}")

    def show_dropdown_menu_from_button(self, widget, folder_id):
        if not self.playlists_db:
            messagebox.showinfo("Playlists", "Create a playlist first using the [+] button above.")
            return

        menu = Menu(self, tearoff=0, bg="#101020", fg="white", activebackground="#a29bfe", activeforeground="black")
        
        def add_to(pl_name):
            if folder_id not in self.playlists_db[pl_name]:
                self.playlists_db[pl_name].append(folder_id)
                self.save_playlists_json()
                if self.current_playlist_name == pl_name:
                    self.build_current_playlist()
                    self.refresh_sidebar()
                messagebox.showinfo("Success", f"Added to: {pl_name}")
            else:
                messagebox.showinfo("Info", "Already in this playlist.")

        for playlist_name in self.playlists_db.keys():
            menu.add_command(label=f"📁 {playlist_name}", command=lambda name=playlist_name: add_to(name))
            
        x = widget.winfo_rootx() + widget.winfo_width() - 100
        y = widget.winfo_rooty() + widget.winfo_height()
        menu.post(x, y)

    # --- TRACK IMPORT SECTION ---
    def browse_mp3_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("Audio Files", "*.mp3")])
        if file_path:
            self.open_import_window(os.path.normpath(file_path))

    def open_import_window(self, mp3_path):
        import_win = ctk.CTkToplevel(self)
        import_win.title("Import into StudioXL")
        import_win.geometry("500x420")
        import_win.resizable(False, False)
        import_win.grab_set() 
        import_win.attributes("-topmost", True)

        self.selected_img_path = ""

        frame = ctk.CTkFrame(import_win, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=30, pady=20)

        ctk.CTkLabel(frame, text="IMPORT NEW TRACK", font=("Impact", 22), text_color="#a29bfe").pack(pady=(0, 15))

        ctk.CTkLabel(frame, text="Artist / Band:", font=("Poppins", 13)).pack(anchor="w")
        entry_artist = ctk.CTkEntry(frame, width=440, placeholder_text="e.g. Daft Punk")
        entry_artist.pack(pady=(0, 15))

        ctk.CTkLabel(frame, text="Track Title:", font=("Poppins", 13)).pack(anchor="w")
        entry_title = ctk.CTkEntry(frame, width=440, placeholder_text="e.g. My Super Song")
        entry_title.pack(pady=(0, 15))
        entry_title.insert(0, os.path.splitext(os.path.basename(mp3_path))[0].replace("_", " "))

        lbl_img_status = ctk.CTkLabel(frame, text="No artwork selected", text_color="gray", font=("Poppins", 11))
        
        def choose_image():
            file_path = filedialog.askopenfilename(filetypes=[("Images", "*.jpg *.jpeg *.png")])
            if file_path:
                self.selected_img_path = file_path
                lbl_img_status.configure(text=f"Artwork: {os.path.basename(file_path)}", text_color="#a29bfe")

        btn_img = ctk.CTkButton(frame, text="📷 Choose Cover Art (Optional)", fg_color="#1b1b3a", hover_color="#2b2b5a", command=choose_image)
        btn_img.pack(fill="x", pady=5)
        lbl_img_status.pack(pady=(0, 20))

        def save_import():
            artiste = entry_artist.get().strip()
            titre = entry_title.get().strip()
            
            if not titre:
                messagebox.showwarning("Warning", "The track title is required!")
                return

            folder_name = f"{artiste} - {titre}" if artiste else titre
            safe_folder_name = "".join(x for x in folder_name if x.isalnum() or x in "._- ").strip().replace(" ", "_")
            
            target_folder = os.path.join(self.music_dir, safe_folder_name)
            if not os.path.exists(target_folder):
                os.makedirs(target_folder)

            final_audio_path = os.path.join(target_folder, "audio.mp3")
            shutil.copy(mp3_path, final_audio_path)

            final_cover_path = os.path.join(target_folder, "cover.jpg")
            if self.selected_img_path and os.path.exists(self.selected_img_path):
                img = Image.open(self.selected_img_path).convert("RGB")
                img.save(final_cover_path, "JPEG")
            else:
                size = (500, 500)
                default_bg = Image.new("RGB", size, "#050510")
                draw = ImageDraw.Draw(default_bg)
                draw.text((160, 160), "🎵", fill="#a29bfe", font_size=150)
                default_bg.save(final_cover_path, "JPEG")

            if self.current_playlist_name != "Library":
                if safe_folder_name not in self.playlists_db[self.current_playlist_name]:
                    self.playlists_db[self.current_playlist_name].append(safe_folder_name)
                    self.save_playlists_json()

            self.scan_songs_folder()
            self.build_current_playlist()
            self.refresh_sidebar()
            import_win.destroy()
            messagebox.showinfo("Success", f"'{titre}' successfully imported into StudioXL!")

        btn_save = ctk.CTkButton(frame, text="✓ VALIDATE AND IMPORT", fg_color="white", text_color="black", font=("Poppins", 14, "bold"), command=save_import)
        btn_save.pack(fill="x", pady=10)

    # --- AUDIO ENGINE LECTURE ---
    def select_track(self, index):
        if not self.playlist: 
            self.title_label.configure(text="StudioXL")
            self.artist_label.configure(text="Empty Playlist")
            self.cover_label.configure(image=None)
            return
            
        self.current_index = index % len(self.playlist)
        track = self.playlist[self.current_index]
        
        self.title_label.configure(text=track["titre"])
        self.artist_label.configure(text=track["artiste"])
        
        if track["cover"] and os.path.exists(track["cover"]):
            try:
                size = (450, 450)
                img_o = Image.open(track["cover"]).convert("RGBA").resize(size)
                mask = Image.new("L", size, 0)
                draw = ImageDraw.Draw(mask)
                draw.rounded_rectangle((0, 0) + size, radius=70, fill=255)
                img_r = Image.new("RGBA", size, (0,0,0,0))
                img_r.paste(img_o, (0,0), mask=mask)
                self.cover_label.configure(image=ctk.CTkImage(img_r, size=size))
            except: 
                self.cover_label.configure(image=None)
        else:
            self.cover_label.configure(image=None)

        pygame.mixer.music.load(track["audio"])
        pygame.mixer.music.play()
        self.play_btn.configure(text="⏸")

    # --- SIDEBAR INTERACTION CONTROL ---
    def toggle_menu(self):
        if self.sidebar_is_open: 
            self.sidebar.grid_forget()
            self.splitter.grid_forget()
            self.grid_columnconfigure(0, minsize=0)
            self.reset_menu_timer()
        else: 
            self.sidebar.grid(row=0, column=0, sticky="nsew")
            self.splitter.grid(row=0, column=1, sticky="nsew")
            self.grid_columnconfigure(0, minsize=self.sidebar_width)
            self.toggle_btn.place(x=20, y=20)
            self.configure(cursor="arrow")
        self.sidebar_is_open = not self.sidebar_is_open

    def toggle_cinema_mode(self, event=None):
        self.is_cinema_mode = not self.is_cinema_mode
        if self.is_cinema_mode:
            self.attributes("-fullscreen", True)
            if self.sidebar_is_open: 
                self.toggle_menu()
            self.splitter.grid_forget()
        else: 
            self.exit_cinema_mode()

    def exit_cinema_mode(self, event=None):
        self.is_cinema_mode = False
        self.attributes("-fullscreen", False)
        self.state('zoomed') 
        self.configure(cursor="arrow")
        self.toggle_btn.place(x=20, y=20)
        if self.sidebar_is_open:
            self.splitter.grid(row=0, column=1, sticky="nsew")

    def on_mouse_move(self, event=None):
        self.toggle_btn.place(x=20, y=20)
        self.configure(cursor="arrow")
        self.reset_menu_timer()

    def reset_menu_timer(self):
        if self.menu_timer is not None: self.after_cancel(self.menu_timer)
        self.menu_timer = self.after(self.inactivity_delay, self.hide_elements)

    def hide_elements(self):
        if self.is_cinema_mode and not self.sidebar_is_open:
            self.toggle_btn.place_forget()  
            self.configure(cursor="none")   

    def toggle_shuffle(self):
        self.is_shuffling = not self.is_shuffling
        self.shuffle_btn.configure(text_color="#a29bfe" if self.is_shuffling else "gray")
        if self.is_shuffling and self.playlist:
            self.shuffle_queue = list(range(len(self.playlist)))
            random.shuffle(self.shuffle_queue)
            if self.current_index in self.shuffle_queue:
                self.shuffle_queue.remove(self.current_index)
                self.shuffle_queue.insert(0, self.current_index)
            self.shuffle_index = 0

    def toggle_loop(self):
        self.is_looping = not self.is_looping
        self.loop_btn.configure(text_color="#a29bfe" if self.is_looping else "gray")

    def click_sidebar_track(self, index):
        self.current_index = index
        if self.is_shuffling:
            self.shuffle_queue = list(range(len(self.playlist)))
            random.shuffle(self.shuffle_queue)
            if self.current_index in self.shuffle_queue:
                self.shuffle_queue.remove(self.current_index)
                self.shuffle_queue.insert(0, self.current_index)
            self.shuffle_index = 0
        self.select_track(self.current_index)

    def toggle_play(self):
        if not self.playlist: return
        if not pygame.mixer.music.get_busy() and pygame.mixer.music.get_pos() == -1:
            self.click_sidebar_track(self.current_index)
        elif pygame.mixer.music.get_busy():
            pygame.mixer.music.pause()
            self.play_btn.configure(text="▶")
        else:
            pygame.mixer.music.unpause()
            self.play_btn.configure(text="⏸")

    def next_track(self):
        if not self.playlist: return
        if self.is_shuffling:
            self.shuffle_index += 1
            if self.shuffle_index >= len(self.shuffle_queue):
                random.shuffle(self.shuffle_queue)
                self.shuffle_index = 0
            next_idx = self.shuffle_queue[self.shuffle_index]
            self.select_track(next_idx)
        else: self.select_track(self.current_index + 1)

    def prev_track(self):
        if not self.playlist: return
        if self.is_shuffling:
            self.shuffle_index -= 1
            if self.shuffle_index < 0: self.shuffle_index = len(self.shuffle_queue) - 1
            next_idx = self.shuffle_queue[self.shuffle_index]
            self.select_track(next_idx)
        else: self.select_track(self.current_index - 1)

    def check_music_end(self):
        if not pygame.mixer.music.get_busy() and self.play_btn.cget("text") == "⏸":
            if self.is_looping: pygame.mixer.music.play()
            else: self.next_track()
        self.after(1000, self.check_music_end)

if __name__ == "__main__":
    app = StudioXL()
    app.mainloop()