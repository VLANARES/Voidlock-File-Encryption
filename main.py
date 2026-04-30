import customtkinter as ctk
from tkinter import filedialog, messagebox
from pathlib import Path
import threading
from core_logic import rsa_core, vault_logic

# --- Cyber Aesthetic ---
ctk.set_appearance_mode("dark")
ACCENT = "#00FF41"
CRITICAL = "#FF003C"
FONT_MONO = ("Courier New", 12)
KEY_ACTION = "black"
KEY_HIGHLIGHT = "#006400"
VAULT_SELECT = "black"
VAULT_HOVER = "gray"


class KeyFrame(ctk.CTkFrame):
    def __init__(self, master, key_bits, on_key_gen_callback):
        super().__init__(master, border_width=1, border_color=ACCENT)

        self.grid_columnconfigure((0, 2), weight=1)

        self.on_key_gen_callback = on_key_gen_callback
        self.key_bits = key_bits

        self.label = ctk.CTkLabel(self, text="[ KEY_MANAGEMENT ]", font=("Courier New", 14, "bold"), text_color=ACCENT)
        self.label.grid(row=0, column=0, columnspan=3, pady=10)

        self.gen_btn = ctk.CTkButton(self, fg_color=KEY_ACTION, font=FONT_MONO, hover_color=KEY_HIGHLIGHT,
                                     text="GENERATE & SAVE", command=self.start_gen_workflow)
        self.gen_btn.grid(row=1, column=0, pady=10, padx=10)

        self.set_key_bit_length_drop = ctk.CTkOptionMenu(self, font=FONT_MONO, dropdown_font=FONT_MONO,
                                                         fg_color=KEY_ACTION, button_color=KEY_ACTION,
                                                         dropdown_fg_color=KEY_ACTION,
                                                         dropdown_hover_color=KEY_HIGHLIGHT,
                                                         values=["256-bit keys", "128-bit keys"],
                                                         command=self.set_bit_length)
        self.set_key_bit_length_drop.grid(row=1, column=1, pady=10, padx=10)

        self.load_btn = ctk.CTkButton(self, fg_color=KEY_ACTION, font=FONT_MONO, hover_color=KEY_HIGHLIGHT,
                                      text="UPLOAD .VOIDLOCK", command=self.load_keys)
        self.load_btn.grid(row=1, column=2, pady=10, padx=10)

        self.status_label = ctk.CTkLabel(self, text="KEYS: UNLOADED", font=FONT_MONO, text_color=CRITICAL)
        self.status_label.grid(row=2, column=0, columnspan=3, pady=5)

    def set_bit_length(self, value):
        if value == "128-bit keys":
            self.key_bits = 2048
        else:
            self.key_bits = 4096

    def start_gen_workflow(self):
        # 1. Force directory selection FIRST
        target_dir = filedialog.askdirectory(title="Select Save Location for .lock folder")
        if not target_dir: return

        self.gen_btn.configure(state="disabled")
        self.status_label.configure(text="STATUS: COMPUTING...", text_color=ACCENT)
        threading.Thread(target=self.run_generation, args=(target_dir,), daemon=True).start()

    def run_generation(self, target_dir):
        pub, priv = rsa_core.generate_keypair(self.key_bits)

        # 2. Automatically save to .lock
        try:
            lock_path = Path(target_dir) / ".lock"
            lock_path.mkdir(parents=True, exist_ok=True)

            with open(lock_path / "public.voidlock", "w") as f:
                f.write(f"{pub[0]},{pub[1]}")
            with open(lock_path / "private.voidlock", "w") as f:
                f.write(f"{priv[0]},{priv[1]}")

            self.after(0, lambda: self.finish_gen(pub, priv, lock_path))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("IO_ERROR", str(e)))

    def finish_gen(self, pub, priv, path):
        self.status_label.configure(text=f"LOADED: {path.name}", text_color=ACCENT)
        self.gen_btn.configure(state="normal")
        self.on_key_gen_callback(pub, priv)

    def load_keys(self):
        file_path = filedialog.askopenfilename(filetypes=[("VoidLock Keys", "*.voidlock")])
        if not file_path: return

        try:
            with open(file_path, "r") as f:
                data = f.read().split(",")
                key = (int(data[0]), int(data[1]))

            # Identify if it's public (e=65537) or private
            if key[0] == 2 ** 32 + 1:
                self.master.public_key = key
                self.status_label.configure(text="PUBLIC_KEY_LOADED", text_color=ACCENT)
            else:
                self.master.private_key = key
                self.status_label.configure(text="PRIVATE_KEY_LOADED", text_color=ACCENT)
        except Exception as e:
            messagebox.showerror("LOAD_ERROR", "Invalid .voidlock file format.")


class VaultFrame(ctk.CTkFrame):
    def __init__(self, master, get_keys_func):
        super().__init__(master, border_width=1, border_color=ACCENT)
        self.get_keys_func = get_keys_func

        # Layout configuration
        self.grid_columnconfigure((0, 1), weight=1)

        # --- ENCRYPTION SECTION ---
        ctk.CTkLabel(self, text="[ ENCRYPTION_OPS ]", text_color=CRITICAL).grid(row=0, column=0, pady=10)
        self.enc_in = None
        self.enc_out = None

        ctk.CTkButton(self, text="SELECT_INPUT", font=FONT_MONO, fg_color=VAULT_SELECT, hover_color=VAULT_HOVER,
                      command=self.set_enc_in).grid(row=1, column=0, pady=5)
        ctk.CTkButton(self, text="SELECT_VOID_OUT", font=FONT_MONO, fg_color=VAULT_SELECT, hover_color=VAULT_HOVER,
                      command=self.set_enc_out).grid(row=2, column=0, pady=5)
        ctk.CTkButton(self, text="EXECUTE_LOCK", fg_color=CRITICAL, font=FONT_MONO, hover_color="black",
                      command=self.run_encrypt).grid(row=3, column=0, pady=15)

        # --- DECRYPTION SECTION ---
        ctk.CTkLabel(self, text="[ DECRYPTION_OPS ]", font=FONT_MONO, text_color=ACCENT).grid(row=0, column=1, pady=10)
        self.dec_in = None
        self.dec_out = None

        ctk.CTkButton(self, font=FONT_MONO, text="SELECT_VOID_IN", fg_color=VAULT_SELECT, hover_color=VAULT_HOVER,
                      command=self.set_dec_in).grid(row=1, column=1, pady=5)
        ctk.CTkButton(self, font=FONT_MONO, text="SELECT_FILE_OUT", fg_color=VAULT_SELECT, hover_color=VAULT_HOVER,
                      command=self.set_dec_out).grid(row=2, column=1, pady=5)
        ctk.CTkButton(self, font=FONT_MONO, text="EXECUTE_UNLOCK", fg_color="#155724", hover_color="black",
                      command=self.run_decrypt).grid(row=3, column=1, pady=15)

    def set_enc_in(self):
        self.enc_in = filedialog.askopenfilename()

    def set_enc_out(self):
        self.enc_out = filedialog.asksaveasfilename(defaultextension=".void")

    def set_dec_in(self):
        self.dec_in = filedialog.askopenfilename(filetypes=[("Void Files", "*.void")])

    def set_dec_out(self):
        self.dec_out = filedialog.asksaveasfilename(title="Name your restored file (no extension needed)")

    def run_encrypt(self):
        pub, _ = self.get_keys_func()
        if not (self.enc_in and self.enc_out and pub):
            messagebox.showerror("ERROR", "Check Inputs/Keys")
            return
        threading.Thread(target=self.threaded_op,
                         args=(vault_logic.encrypt_file, self.enc_in, pub, self.enc_out)).start()

    def run_decrypt(self):
        _, priv = self.get_keys_func()
        if not (self.dec_in and self.dec_out and priv):
            messagebox.showerror("ERROR", "Check Inputs/Keys")
            return
        threading.Thread(target=self.threaded_op,
                         args=(vault_logic.decrypt_file, self.dec_in, priv, self.dec_out)).start()

    def threaded_op(self, func, *args):
        success, msg = func(*args)
        self.after(0, lambda: messagebox.showinfo("RESULT", msg) if success else messagebox.showerror("FAILURE", msg))


class VoidLockApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("VoidLock v2.0")
        self.geometry("700x500")
        self.configure(fg_color="#050505")

        self.public_key = None
        self.private_key = None

        self.grid_columnconfigure(0, weight=1)
        self.k_frame = KeyFrame(self, 4096, self.update_keys)
        self.k_frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")

        self.v_frame = VaultFrame(self, self.provide_keys)
        self.v_frame.grid(row=1, column=0, padx=20, pady=20, sticky="nsew")

    def update_keys(self, pub, priv):
        self.public_key, self.private_key = pub, priv

    def provide_keys(self):
        return self.public_key, self.private_key


if __name__ == "__main__":
    app = VoidLockApp()
    app.mainloop()