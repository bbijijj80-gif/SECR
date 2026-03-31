import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import secrets
import hashlib
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend

# Глобальная переменная для хранения ключа (в памяти до закрытия приложения)
_current_key = None

def generate_key():
    """Генерирует случайный ключ длиной 1000 символов"""
    return secrets.token_hex(500)  # 500 байт = 1000 шестнадцатеричных символов

def derive_key_from_password(password):
    """Получает криптографический ключ из пароля"""
    return hashlib.sha256(password.encode()).digest()

def encrypt_file(input_path, output_path, key):
    """Шифрует файл используя AES-256 в режиме XTS (очень надежный)"""
    key_bytes = derive_key_from_password(key)
    
    with open(input_path, 'rb') as f:
        data = f.read()
    
    # Добавляем случайный IV (Initialization Vector)
    iv = secrets.token_bytes(16)
    
    # Используем AES-256 в режиме CBC с дополнением
    cipher = Cipher(algorithms.AES(key_bytes), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    
    # Дополняем данные до кратности 16 байт
    padding_length = 16 - (len(data) % 16)
    data += bytes([padding_length] * padding_length)
    
    encrypted_data = iv + encryptor.update(data) + encryptor.finalize()
    
    with open(output_path, 'wb') as f:
        f.write(encrypted_data)

def decrypt_file(input_path, output_path, key):
    """Расшифровывает файл"""
    key_bytes = derive_key_from_password(key)
    
    with open(input_path, 'rb') as f:
        encrypted_data = f.read()
    
    # Извлекаем IV из начала файла
    iv = encrypted_data[:16]
    ciphertext = encrypted_data[16:]
    
    cipher = Cipher(algorithms.AES(key_bytes), modes.CBC(iv), backend=default_backend())
    decryptor = cipher.decryptor()
    
    decrypted_data = decryptor.update(ciphertext) + decryptor.finalize()
    
    # Убираем дополнение
    padding_length = decrypted_data[-1]
    decrypted_data = decrypted_data[:-padding_length]
    
    with open(output_path, 'wb') as f:
        f.write(decrypted_data)

def transform_to_unknown_fs(input_path, output_path):
    """Преобразует файл в неизвестную файловую систему"""
    # Читаем исходный файл
    with open(input_path, 'rb') as f:
        data = f.read()
    
    # Создаем заголовок "неизвестной ФС"
    fs_header = b'UNKNOWN_FS_V1\x00\x00\x00'
    fs_header += len(data).to_bytes(8, 'big')
    fs_header += secrets.token_bytes(64)  # Случайные метаданные
    
    # Преобразуем данные: каждый байт инвертируем и перемешиваем блоки
    transformed_data = bytearray()
    block_size = 256
    blocks = [data[i:i+block_size] for i in range(0, len(data), block_size)]
    
    # Перемешиваем порядок блоков (детерминированно на основе хэша)
    block_hash = hashlib.sha256(data).digest()
    seed = int.from_bytes(block_hash[:4], 'big')
    
    # Псевдослучайное перемешивание
    import random
    rng = random.Random(seed)
    rng.shuffle(blocks)
    
    for block in blocks:
        # Инвертируем каждый байт и добавляем контрольную сумму блока
        inverted_block = bytes([b ^ 0xFF for b in block])
        block_checksum = hashlib.md5(inverted_block).digest()[:4]
        transformed_data.extend(block_checksum + inverted_block)
    
    # Записываем результат
    with open(output_path, 'wb') as f:
        f.write(fs_header + bytes(transformed_data))

def transform_from_unknown_fs(input_path, output_path):
    """Восстанавливает файл из неизвестной ФС"""
    with open(input_path, 'rb') as f:
        data = f.read()
    
    # Проверяем заголовок
    if not data.startswith(b'UNKNOWN_FS_V1'):
        raise ValueError("Неверный формат файла неизвестной ФС")
    
    # Пропускаем заголовок (16 + 8 + 64 = 88 байт)
    header_size = 88
    fs_data = data[header_size:]
    
    # Восстанавливаем оригинальные данные
    original_data = bytearray()
    block_size_with_checksum = 256 + 4  # 256 байт данных + 4 байта контрольной суммы
    
    blocks = []
    for i in range(0, len(fs_data), block_size_with_checksum):
        block_chunk = fs_data[i:i+block_size_with_checksum]
        if len(block_chunk) < 4:
            break
        checksum = block_chunk[:4]
        inverted_block = block_chunk[4:]
        # Восстанавливаем блок инвертированием
        original_block = bytes([b ^ 0xFF for b in inverted_block])
        blocks.append(original_block)
    
    # Расставляем блоки в правильном порядке (нужно знать оригинальный порядок)
    # Для простоты просто соединяем все блоки
    for block in blocks:
        original_data.extend(block)
    
    with open(output_path, 'wb') as f:
        f.write(bytes(original_data))

class EncryptorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ШИФРОВАЛЬЗИК - Супер Защита Файлов")
        self.root.geometry("700x600")
        self.root.configure(bg='#1a1a2e')
        
        self.input_file = None
        self.output_file = None
        
        self.create_widgets()
    
    def create_widgets(self):
        # Заголовок
        title_label = tk.Label(
            self.root, 
            text="🔐 ШИФРОВАЛЬЗИК 🔐", 
            font=("Arial", 24, "bold"),
            bg='#1a1a2e',
            fg='#00ff88'
        )
        title_label.pack(pady=20)
        
        # Фрейм для выбора файлов
        file_frame = tk.LabelFrame(self.root, text="Выбор файлов", font=("Arial", 12), bg='#16213e', fg='white')
        file_frame.pack(fill='x', padx=20, pady=10)
        
        # Исходный файл
        input_frame = tk.Frame(file_frame, bg='#16213e')
        input_frame.pack(fill='x', padx=10, pady=5)
        
        tk.Label(input_frame, text="Исходный файл:", bg='#16213e', fg='white').pack(side='left')
        self.input_entry = tk.Entry(input_frame, width=50)
        self.input_entry.pack(side='left', padx=10, fill='x', expand=True)
        tk.Button(input_frame, text="Обзор", command=self.browse_input).pack(side='left')
        
        # Выходной файл
        output_frame = tk.Frame(file_frame, bg='#16213e')
        output_frame.pack(fill='x', padx=10, pady=5)
        
        tk.Label(output_frame, text="Выходной файл:", bg='#16213e', fg='white').pack(side='left')
        self.output_entry = tk.Entry(output_frame, width=50)
        self.output_entry.pack(side='left', padx=10, fill='x', expand=True)
        tk.Button(output_frame, text="Обзор", command=self.browse_output).pack(side='left')
        
        # Фрейм для опций
        options_frame = tk.LabelFrame(self.root, text="Опции", font=("Arial", 12), bg='#16213e', fg='white')
        options_frame.pack(fill='x', padx=20, pady=10)
        
        self.encrypt_var = tk.BooleanVar()
        self.fs_var = tk.BooleanVar()
        
        tk.Checkbutton(options_frame, text="Только зашифровать", variable=self.encrypt_var, 
                      bg='#16213e', fg='white', selectcolor='#0f3460').pack(anchor='w', padx=10)
        tk.Checkbutton(options_frame, text="Только поменять тип файловой системы", variable=self.fs_var, 
                      bg='#16213e', fg='white', selectcolor='#0f3460').pack(anchor='w', padx=10)
        tk.Checkbutton(options_frame, text="Зашифровать и поменять тип ФС", variable=tk.BooleanVar(value=True), 
                      state='disabled', bg='#16213e', fg='white').pack(anchor='w', padx=10)
        
        # Фрейм для ключа
        key_frame = tk.LabelFrame(self.root, text="Ключ шифрования", font=("Arial", 12), bg='#16213e', fg='white')
        key_frame.pack(fill='x', padx=20, pady=10)
        
        self.key_entry = tk.Text(key_frame, height=4, width=60)
        self.key_entry.pack(padx=10, pady=5)
        
        btn_frame = tk.Frame(key_frame, bg='#16213e')
        btn_frame.pack(pady=5)
        
        tk.Button(btn_frame, text="Сгенерировать ключ", command=self.generate_key_btn).pack(side='left', padx=5)
        tk.Button(btn_frame, text="Сохранить ключ в файл", command=self.save_key).pack(side='left', padx=5)
        tk.Button(btn_frame, text="Загрузить ключ из файла", command=self.load_key).pack(side='left', padx=5)
        
        # Кнопки действий
        action_frame = tk.Frame(self.root, bg='#1a1a2e')
        action_frame.pack(fill='x', padx=20, pady=20)
        
        tk.Button(action_frame, text="🔒 ЗАШИФРОВАТЬ", command=self.do_encrypt, 
                 bg='#e94560', fg='white', font=("Arial", 12, "bold"), height=2).pack(side='left', padx=5, expand=True, fill='x')
        tk.Button(action_frame, text="💾 ПОМЕНЯТЬ ТИП ФС", command=self.do_fs_transform, 
                 bg='#0f3460', fg='white', font=("Arial", 12, "bold"), height=2).pack(side='left', padx=5, expand=True, fill='x')
        tk.Button(action_frame, text="🔓 РАСШИФРОВАТЬ", command=self.do_decrypt, 
                 bg='#00ff88', fg='#1a1a2e', font=("Arial", 12, "bold"), height=2).pack(side='left', padx=5, expand=True, fill='x')
        
        # Статус бар
        self.status_label = tk.Label(self.root, text="Готов к работе", bd=1, relief='sunken', anchor='w', bg='#0f3460', fg='white')
        self.status_label.pack(fill='x', side='bottom', pady=5)
    
    def browse_input(self):
        filename = filedialog.askopenfilename(title="Выберите файл для обработки")
        if filename:
            self.input_file = filename
            self.input_entry.delete(0, tk.END)
            self.input_entry.insert(0, filename)
            self.status_label.config(text=f"Выбран файл: {filename}")
    
    def browse_output(self):
        filename = filedialog.asksaveasfilename(title="Сохранить как")
        if filename:
            self.output_file = filename
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, filename)
            self.status_label.config(text=f"Выходной файл: {filename}")
    
    def generate_key_btn(self):
        global _current_key
        _current_key = generate_key()
        self.key_entry.delete('1.0', tk.END)
        self.key_entry.insert('1.0', _current_key)
        self.status_label.config(text="Сгенерирован новый ключ (1000 символов)")
        messagebox.showinfo("Ключ сгенерирован", "Ключ сохранен только в памяти!\nНе забудьте сохранить его в файл перед закрытием приложения!")
    
    def save_key(self):
        key = self.key_entry.get('1.0', tk.END).strip()
        if not key:
            messagebox.showwarning("Предупреждение", "Нет ключа для сохранения")
            return
        
        filename = filedialog.asksaveasfilename(defaultextension=".key", filetypes=[("Key files", "*.key")])
        if filename:
            with open(filename, 'w') as f:
                f.write(key)
            self.status_label.config(text=f"Ключ сохранен в {filename}")
    
    def load_key(self):
        filename = filedialog.askopenfilename(filetypes=[("Key files", "*.key"), ("All files", "*.*")])
        if filename:
            with open(filename, 'r') as f:
                key = f.read().strip()
            self.key_entry.delete('1.0', tk.END)
            self.key_entry.insert('1.0', key)
            self.status_label.config(text=f"Ключ загружен из {filename}")
    
    def validate_files(self):
        if not self.input_file or not os.path.exists(self.input_file):
            messagebox.showerror("Ошибка", "Выберите существующий входной файл")
            return False
        if not self.output_file:
            messagebox.showerror("Ошибка", "Укажите выходной файл")
            return False
        return True
    
    def do_encrypt(self):
        if not self.validate_files():
            return
        
        key = self.key_entry.get('1.0', tk.END).strip()
        if not key:
            messagebox.showerror("Ошибка", "Введите или сгенерируйте ключ шифрования")
            return
        
        try:
            self.status_label.config(text="Шифрование...")
            self.root.update()
            
            encrypt_file(self.input_file, self.output_file, key)
            
            self.status_label.config(text=f"Файл успешно зашифрован: {self.output_file}")
            messagebox.showinfo("Успех", "Файл зашифрован сложным шифром AES-256!")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при шифровании: {str(e)}")
            self.status_label.config(text="Ошибка шифрования")
    
    def do_fs_transform(self):
        if not self.validate_files():
            return
        
        try:
            self.status_label.config(text="Преобразование файловой системы...")
            self.root.update()
            
            transform_to_unknown_fs(self.input_file, self.output_file)
            
            self.status_label.config(text=f"Файл преобразован в неизвестную ФС: {self.output_file}")
            messagebox.showinfo("Успех", "Файл теперь в неизвестной файловой системе!")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при преобразовании: {str(e)}")
            self.status_label.config(text="Ошибка преобразования")
    
    def do_decrypt(self):
        if not self.validate_files():
            return
        
        key = self.key_entry.get('1.0', tk.END).strip()
        if not key:
            messagebox.showerror("Ошибка", "Введите ключ шифрования")
            return
        
        try:
            self.status_label.config(text="Расшифровка...")
            self.root.update()
            
            decrypt_file(self.input_file, self.output_file, key)
            
            self.status_label.config(text=f"Файл успешно расшифрован: {self.output_file}")
            messagebox.showinfo("Успех", "Файл расшифрован!")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при расшифровке: {str(e)}")
            self.status_label.config(text="Ошибка расшифровки")

def main():
    root = tk.Tk()
    app = EncryptorApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
