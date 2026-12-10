"""Tokens are not words. Compare token counts for the same idea in different scripts.
tiktoken's cl100k_base is a *proxy*: every provider has its own tokenizer, so use API usage fields for real numbers."""
import tiktoken

samples = {
    "English": "My debit card is lost. Please block it and issue a new one.",
    "Hindi": "मेरा डेबिट कार्ड खो गया है। कृपया इसे ब्लॉक करें और नया कार्ड जारी करें।",
    "Telugu": "నా డెబిట్ కార్డ్ పోయింది. దయచేసి దాన్ని బ్లాక్ చేసి కొత్త కార్డ్ జారీ చేయండి.",
    "JSON": '{"vendor_name": "Acme", "invoice_number": "INV-1", "total_amount": 1200.5}',
    "Python": "def add(a, b):\n    return a + b\n",
}
enc = tiktoken.get_encoding("cl100k_base")
for k, v in samples.items():
    t = len(enc.encode(v))
    print(f"{k:<8} chars={len(v):<4} tokens={t:<4} chars/token={len(v)/t:.1f}")
