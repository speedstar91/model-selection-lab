"""Back-of-envelope GPU memory for serving an open-weight model."""


def estimate_gb(params_b, bits=16, context=8192, layers=32, kv_heads=8, head_dim=128, batch=1, kv_bits=16):
    weights = params_b * 1e9 * bits / 8 / 1e9
    kv = 2 * layers * kv_heads * head_dim * context * batch * kv_bits / 8 / 1e9   # K and V
    return {"weights_gb": round(weights, 1), "kv_cache_gb": round(kv, 2),
            "total_gb": round((weights + kv) * 1.2, 1)}   # +20% runtime overhead
