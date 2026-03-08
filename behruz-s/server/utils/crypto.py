"""
C2 Framework - Encryption Utilities
AES-256 encryption/decryption for secure communication
"""
import base64
import hashlib
import secrets
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

class AESCipher:
    """AES-256-CBC encryption handler"""
    
    def __init__(self, key: str):
        """
        Initialize with encryption key
        
        Args:
            key: String key (will be hashed to 256 bits)
        """
        self.key = hashlib.sha256(key.encode()).digest()
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt plaintext string
        
        Args:
            plaintext: String to encrypt
            
        Returns:
            Base64 encoded encrypted string (IV + ciphertext)
        """
        iv = secrets.token_bytes(16)
        cipher = AES.new(self.key, AES.MODE_CBC, iv)
        padded_data = pad(plaintext.encode('utf-8'), AES.block_size)
        ciphertext = cipher.encrypt(padded_data)
        
        # Combine IV and ciphertext, encode as base64
        encrypted = base64.b64encode(iv + ciphertext).decode('utf-8')
        return encrypted
    
    def decrypt(self, encrypted: str) -> str:
        """
        Decrypt encrypted string
        
        Args:
            encrypted: Base64 encoded encrypted string
            
        Returns:
            Decrypted plaintext string
        """
        try:
            data = base64.b64decode(encrypted)
            iv = data[:16]
            ciphertext = data[16:]
            
            cipher = AES.new(self.key, AES.MODE_CBC, iv)
            padded_plaintext = cipher.decrypt(ciphertext)
            plaintext = unpad(padded_plaintext, AES.block_size)
            
            return plaintext.decode('utf-8')
        except Exception as e:
            raise ValueError(f"Decryption failed: {str(e)}")


def generate_key() -> str:
    """Generate a random 256-bit key as hex string"""
    return secrets.token_hex(32)


def hash_data(data: str) -> str:
    """Create SHA-256 hash of data"""
    return hashlib.sha256(data.encode()).hexdigest()
