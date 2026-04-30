from cryptography.fernet import Fernet
from core_logic import rsa_core
from pathlib import Path


def get_header_size(n):
    return (n.bit_length() + 7) // 8


def encrypt_file(file_path, public_key, output_void_filename_path):
    try:
        e, n = public_key
        header_size = get_header_size(n)
        input_path = Path(file_path)

        extension = input_path.suffix.encode('utf-8')
        ext_len = len(extension)

        if ext_len > 255: return False, "Extension too long."

        session_key = Fernet.generate_key()
        f = Fernet(session_key)

        with open(input_path, 'rb') as file:
            file_data = file.read()

        encrypted_data = f.encrypt(file_data)

        key_int = int.from_bytes(session_key, "big")
        encrypted_key_int = rsa_core.square_and_multiply(key_int, e, n)
        encrypted_key_bytes = encrypted_key_int.to_bytes(header_size, 'big')

        # Ensure the output has the .void suffix
        final_output = Path(output_void_filename_path).with_suffix(".void")
        with open(final_output, 'wb') as void_file:
            void_file.write(encrypted_key_bytes)
            void_file.write(ext_len.to_bytes(1, 'big'))
            void_file.write(extension)
            void_file.write(encrypted_data)

        return True, f"Locked to: {final_output.name}"
    except Exception as e:
        return False, str(e)


def decrypt_file(void_path, private_key, output_filename_path):
    try:
        d, n = private_key
        header_size = get_header_size(n)
        void_path = Path(void_path)

        with open(void_path, 'rb') as void_file:
            encrypted_key_bytes = void_file.read(header_size)
            ext_len_byte = void_file.read(1)
            if not ext_len_byte: return False, "Corrupt metadata."

            ext_len = int.from_bytes(ext_len_byte, 'big')
            extension = void_file.read(ext_len).decode('utf-8')
            encrypted_file_data = void_file.read()

        encrypted_key_int = int.from_bytes(encrypted_key_bytes, "big")
        decrypted_key_int = rsa_core.square_and_multiply(encrypted_key_int, d, n)
        session_key = decrypted_key_int.to_bytes(44, "big")

        f = Fernet(session_key)
        decrypted_data = f.decrypt(encrypted_file_data)

        # Preserve original extension provided by metadata
        final_save = Path(output_filename_path).with_suffix(extension)

        with open(final_save, 'wb') as original_file:
            original_file.write(decrypted_data)

        return True, f"Restored as: {final_save.name}"
    except Exception as e:
        return False, str(e)