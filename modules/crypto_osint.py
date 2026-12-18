import hashlib
import json
import re
import time
import urllib.parse
from datetime import datetime, timezone
from .ui import *
from .net import fetch, jget

if "panel" not in globals():
    def panel(title, rows):
        print("\n  " + col(str(title), "cyan"))
        for row in rows:
            if isinstance(row, (list, tuple)) and len(row) >= 2:
                kv(row[0], row[1])
            elif row not in (None, ""):
                print("    " + str(row))

if "table" not in globals():
    def table(headers, rows):
        rows = [[str(c) for c in r] for r in rows]
        widths = [max([len(str(headers[i]))] + [len(r[i]) if i < len(r) else 0 for r in rows]) for i in range(len(headers))]
        print("  " + "  ".join(col(str(headers[i]).ljust(widths[i]), "cyan") for i in range(len(headers))))
        print("  " + "  ".join("-" * w for w in widths))
        for r in rows:
            print("  " + "  ".join((r[i] if i < len(r) else "").ljust(widths[i]) for i in range(len(headers))))

B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
B58_RIPPLE = "rpshnaf39wBUDNEGHJKLM4PQRST7VWXYZ2bcdeCg65jkm8oFqi1tuvAxyz"
BECH32_CHARS = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
KNOWN = {
    "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa": "Bitcoin genesis block coinbase address (Satoshi Nakamoto era); coins here are generally considered unspendable / symbolic",
    "1BitcoinEaterAddressDontSendf59kuE": "Known BTC burn / eater address",
    "1111111111111111111114oLvT2": "Known BTC burn-style address",
    "0x0000000000000000000000000000000000000000": "Ethereum zero address (burn / null)",
    "0x000000000000000000000000000000000000dead": "Ethereum burn address (0x...dEaD)",
    "0xd8da6bf26964af9d7eed9e03e53415d37aa96045": "vitalik.eth (Vitalik Buterin, publicly known)",
    "0xde0b295669a9fd93d5f28d9ec85e40f4cb697bae": "Ethereum Foundation / early known address (publicly labelled by explorers)",
    "T9yD14Nj9j7xAB4dbGeiX9h8unkKHxuWwb": "TRON burn / black-hole style address (publicly labelled)",
}
EXPLORERS = {
    "BTC": [("Blockstream", "https://blockstream.info/address/{a}"), ("mempool.space", "https://mempool.space/address/{a}"), ("Blockchain.com", "https://www.blockchain.com/explorer/addresses/btc/{a}"), ("Blockchair", "https://blockchair.com/bitcoin/address/{a}")],
    "ETH": [("Etherscan", "https://etherscan.io/address/{a}"), ("Blockscout", "https://eth.blockscout.com/address/{a}"), ("Blockchair", "https://blockchair.com/ethereum/address/{a}"), ("Ethplorer", "https://ethplorer.io/address/{a}")],
    "LTC": [("Blockchair", "https://blockchair.com/litecoin/address/{a}"), ("Litecoinspace", "https://litecoinspace.org/address/{a}"), ("BlockCypher", "https://live.blockcypher.com/ltc/address/{a}/")],
    "DOGE": [("Blockchair", "https://blockchair.com/dogecoin/address/{a}"), ("BlockCypher", "https://live.blockcypher.com/doge/address/{a}/"), ("Dogechain", "https://dogechain.info/address/{a}")],
    "TRX": [("Tronscan", "https://tronscan.org/#/address/{a}"), ("TronExplorer", "https://tronexplorer.com/address/{a}")],
    "SOL": [("Solscan", "https://solscan.io/account/{a}"), ("Solana Explorer", "https://explorer.solana.com/address/{a}"), ("SolanaFM", "https://solana.fm/address/{a}")],
    "XRP": [("XRPL Explorer", "https://livenet.xrpl.org/accounts/{a}"), ("Bithomp", "https://bithomp.com/explorer/{a}"), ("XRPScan", "https://xrpscan.com/account/{a}")],
}
PRICE_IDS = {"BTC": ("bitcoin", "btc-bitcoin"), "ETH": ("ethereum", "eth-ethereum"), "LTC": ("litecoin", "ltc-litecoin"), "DOGE": ("dogecoin", "doge-dogecoin"), "TRX": ("tron", "trx-tron"), "SOL": ("solana", "sol-solana"), "XRP": ("ripple", "xrp-xrp")}
DECIMALS = {"BTC": 8, "ETH": 18, "LTC": 8, "DOGE": 8, "TRX": 6, "SOL": 9, "XRP": 6}

def _b58decode(s, alphabet=B58):
    n = 0
    for ch in s:
        if ch not in alphabet:
            return None
        n = n * 58 + alphabet.index(ch)
    pad = len(s) - len(s.lstrip(alphabet[0]))
    body = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    return b"\x00" * pad + body

def _b58check(s, alphabet=B58):
    raw = _b58decode(s, alphabet)
    if raw is None or len(raw) < 5:
        return None, False
    payload, check = raw[:-4], raw[-4:]
    ok_check = hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4] == check
    return payload, ok_check

def _bech32_polymod(values):
    gen = [0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3]
    chk = 1
    for v in values:
        b = chk >> 25
        chk = ((chk & 0x1ffffff) << 5) ^ v
        for i in range(5):
            if (b >> i) & 1:
                chk ^= gen[i]
    return chk

def _bech32_decode(addr):
    low = addr.lower()
    if addr != low and addr != addr.upper():
        return None
    pos = low.rfind("1")
    if pos < 1 or pos + 7 > len(low):
        return None
    hrp = low[:pos]
    try:
        data = [BECH32_CHARS.index(c) for c in low[pos + 1:]]
    except ValueError:
        return None
    const = _bech32_polymod([ord(c) >> 5 for c in hrp] + [0] + [ord(c) & 31 for c in hrp] + data)
    if const == 1:
        encoding = "bech32"
    elif const == 0x2bc830a3:
        encoding = "bech32m"
    else:
        return {"hrp": hrp, "valid": False, "encoding": None, "witness_version": None, "program": None}
    payload = data[:-6]
    if not payload:
        return {"hrp": hrp, "valid": False, "encoding": encoding, "witness_version": None, "program": None}
    version = payload[0]
    acc = 0
    bits = 0
    program = bytearray()
    for v in payload[1:]:
        acc = (acc << 5) | v
        bits += 5
        while bits >= 8:
            bits -= 8
            program.append((acc >> bits) & 0xff)
    return {"hrp": hrp, "valid": True, "encoding": encoding, "witness_version": version, "program": bytes(program)}

_KECCAK_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808a, 0x8000000080008000, 0x000000000000808b, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009, 0x000000000000008a, 0x0000000000000088, 0x0000000080008009, 0x000000008000000a, 0x000000008000808b, 0x800000000000008b, 0x8000000000008089, 0x8000000000008003, 0x8000000000008002, 0x8000000000000080, 0x000000000000800a, 0x800000008000000a, 0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_KECCAK_R = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]

def _rol64(x, n):
    return ((x << n) | (x >> (64 - n))) & 0xffffffffffffffff if n else x

def _keccak_f(state):
    for rc in _KECCAK_RC:
        c = [state[x] ^ state[x + 5] ^ state[x + 10] ^ state[x + 15] ^ state[x + 20] for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rol64(c[(x + 1) % 5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5):
                state[x + 5 * y] ^= d[x]
        b = [0] * 25
        for x in range(5):
            for y in range(5):
                b[y + 5 * ((2 * x + 3 * y) % 5)] = _rol64(state[x + 5 * y], _KECCAK_R[x][y])
        for x in range(5):
            for y in range(5):
                state[x + 5 * y] = b[x + 5 * y] ^ ((~b[((x + 1) % 5) + 5 * y]) & b[((x + 2) % 5) + 5 * y])
                state[x + 5 * y] &= 0xffffffffffffffff
        state[0] ^= rc

def _keccak256(data):
    rate = 136
    state = [0] * 25
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate != rate - 1:
        padded.append(0)
    padded.append(0x80)
    for off in range(0, len(padded), rate):
        block = padded[off:off + rate]
        for i in range(rate // 8):
            state[i] ^= int.from_bytes(block[i * 8:(i + 1) * 8], "little")
        _keccak_f(state)
    out = b""
    while len(out) < 32:
        for i in range(rate // 8):
            out += state[i].to_bytes(8, "little")
        if len(out) < 32:
            _keccak_f(state)
    return out[:32]

def _eip55(addr):
    body = addr[2:].lower()
    digest = _keccak256(body.encode()).hex()
    out = "0x" + "".join(c.upper() if c in "abcdef" and int(digest[i], 16) >= 8 else c for i, c in enumerate(body))
    has_mixed = any(c.islower() for c in addr[2:]) and any(c.isupper() for c in addr[2:])
    return out, (addr == out if has_mixed else None), has_mixed

def _detect(addr):
    a = addr.strip()
    info_d = {"address": a, "chain": None, "valid": False, "checksum_valid": None, "address_type": None, "notes": []}
    if re.fullmatch(r"0x[0-9a-fA-F]{40}", a):
        checksummed, valid, mixed = _eip55(a)
        info_d.update(chain="ETH", valid=True, checksum_valid=valid, address_type="EOA or contract (checked on-chain)", checksummed=checksummed)
        info_d["notes"].append("EIP-55 mixed-case checksum verified" if valid else "All one case: no EIP-55 checksum embedded" if not mixed else "EIP-55 checksum MISMATCH — possible typo")
        return info_d
    if a == "1" * 32:
        info_d.update(chain="SOL", valid=True, checksum_valid=None, address_type="Solana System Program (32 zero bytes)")
        info_d["notes"].append("Solana System Program address")
        return info_d
    low = a.lower()
    if low.startswith(("bc1", "tb1", "ltc1")):
        dec = _bech32_decode(a)
        chain = "LTC" if low.startswith("ltc1") else "BTC"
        if dec and dec["valid"]:
            plen = len(dec["program"] or b"")
            ver = dec["witness_version"]
            atype = "P2WPKH (SegWit v0)" if ver == 0 and plen == 20 else "P2WSH (SegWit v0)" if ver == 0 and plen == 32 else "P2TR (Taproot v1)" if ver == 1 and plen == 32 else f"Witness v{ver}, {plen}-byte program"
            info_d.update(chain=chain, valid=True, checksum_valid=True, address_type=atype, encoding=dec["encoding"], hrp=dec["hrp"], witness_version=ver, program_bytes=plen)
            if ver == 1 and dec["encoding"] != "bech32m":
                info_d["notes"].append("Taproot should use bech32m encoding")
                info_d["valid"] = False
            if ver == 0 and dec["encoding"] != "bech32":
                info_d["notes"].append("SegWit v0 should use bech32 encoding")
                info_d["valid"] = False
        else:
            info_d.update(chain=chain, valid=False, checksum_valid=False, address_type="SegWit/Taproot (bech32)")
            info_d["notes"].append("Bech32/bech32m checksum FAILED")
        return info_d
    if re.fullmatch(r"[13][1-9A-HJ-NP-Za-km-z]{25,34}", a):
        payload, ok_check = _b58check(a)
        ver = payload[0] if payload else None
        info_d.update(chain="BTC", valid=bool(ok_check and payload and len(payload) == 21), checksum_valid=ok_check, address_type="P2PKH (legacy)" if ver == 0x00 else "P2SH (nested SegWit / multisig)" if ver == 0x05 else f"Base58 version 0x{ver:02x}" if ver is not None else None, version_byte=ver)
        return info_d
    if re.fullmatch(r"[LM3][1-9A-HJ-NP-Za-km-z]{25,34}", a) and a[0] in "LM":
        payload, ok_check = _b58check(a)
        ver = payload[0] if payload else None
        info_d.update(chain="LTC", valid=bool(ok_check and payload and len(payload) == 21), checksum_valid=ok_check, address_type="P2PKH (LTC legacy)" if ver == 0x30 else "P2SH (LTC)" if ver in (0x32, 0x05) else f"Base58 version 0x{ver:02x}" if ver is not None else None, version_byte=ver)
        return info_d
    if re.fullmatch(r"D[5-9A-HJ-NP-U][1-9A-HJ-NP-Za-km-z]{32}", a):
        payload, ok_check = _b58check(a)
        ver = payload[0] if payload else None
        info_d.update(chain="DOGE", valid=bool(ok_check and payload and len(payload) == 21), checksum_valid=ok_check, address_type="P2PKH (DOGE)" if ver == 0x1e else "P2SH (DOGE)" if ver == 0x16 else f"Base58 version 0x{ver:02x}" if ver is not None else None, version_byte=ver)
        return info_d
    if re.fullmatch(r"T[1-9A-HJ-NP-Za-km-z]{33}", a):
        payload, ok_check = _b58check(a)
        ver = payload[0] if payload else None
        info_d.update(chain="TRX", valid=bool(ok_check and payload and len(payload) == 21 and ver == 0x41), checksum_valid=ok_check, address_type="TRON account (0x41 prefix)", version_byte=ver, hex_address=payload.hex() if payload else None)
        return info_d
    if re.fullmatch(r"r[1-9A-HJ-NP-Za-km-z]{24,34}", a):
        payload, ok_check = _b58check(a, B58_RIPPLE)
        ver = payload[0] if payload else None
        if payload and len(payload) == 21 and ver == 0x00:
            info_d.update(chain="XRP", valid=bool(ok_check), checksum_valid=ok_check, address_type="XRPL classic address", version_byte=ver)
            return info_d
    if re.fullmatch(r"[1-9A-HJ-NP-Za-km-z]{32,44}", a):
        raw = _b58decode(a)
        if raw is not None and len(raw) == 32:
            info_d.update(chain="SOL", valid=True, checksum_valid=None, address_type="Solana public key (32-byte base58, no checksum)", program_bytes=32)
            info_d["notes"].append("Solana addresses carry no checksum — a typo still looks valid")
            return info_d
    info_d["notes"].append("No supported chain matched (BTC/ETH/LTC/DOGE/TRX/SOL/XRP)")
    return info_d

def _fmt_ts(ts):
    if not ts:
        return None
    try:
        return datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except Exception:
        return None

def _price(chain):
    cg, paprika = PRICE_IDS.get(chain, (None, None))
    if cg:
        try:
            s, d = jget(f"https://api.coingecko.com/api/v3/simple/price?ids={cg}&vs_currencies=usd&include_24hr_change=true", timeout=7)
            if s == 200 and isinstance(d, dict) and isinstance(d.get(cg), dict) and d[cg].get("usd"):
                return {"usd": d[cg]["usd"], "change_24h": d[cg].get("usd_24h_change"), "source": "CoinGecko"}
        except Exception:
            pass
    if paprika:
        try:
            s, d = jget(f"https://api.coinpaprika.com/v1/tickers/{paprika}", timeout=7)
            q = ((d or {}).get("quotes") or {}).get("USD") or {}
            if q.get("price"):
                return {"usd": q["price"], "change_24h": q.get("percent_change_24h"), "source": "CoinPaprika"}
        except Exception:
            pass
    return {}

def _rpc(url, method, params, timeout=8):
    s, body, h, u = fetch(url, timeout=timeout, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(), headers={"Content-Type": "application/json"})
    try:
        d = json.loads(body)
    except Exception:
        return None, f"HTTP {s}, non-JSON reply"
    if isinstance(d, dict) and d.get("error"):
        return None, str(d["error"])[:160]
    return (d.get("result") if isinstance(d, dict) else None), None

def _btc(addr, result):
    bases = ["https://blockstream.info/api", "https://btcscan.org/api", "https://mempool.space/api"]
    used = None
    data = None
    errors = []
    for base in bases:
        try:
            s, d = jget(f"{base}/address/{addr}", timeout=10)
            if s == 200 and isinstance(d, dict) and "chain_stats" in d:
                used, data = base, d
                break
            errors.append(f"{base} HTTP {s}")
        except Exception as e:
            errors.append(f"{base}: {e}")
    if not data:
        result["errors"].append("BTC explorers unreachable: " + "; ".join(errors) + "; trying BlockCypher fallback")
        _blockcypher(addr, result, "BTC")
        return
    result["source"] = used
    chain = data.get("chain_stats") or {}
    mem = data.get("mempool_stats") or {}
    funded = chain.get("funded_txo_sum", 0)
    spent = chain.get("spent_txo_sum", 0)
    bal = (funded - spent) / 1e8
    result.update(balance=bal, total_received=funded / 1e8, total_sent=spent / 1e8, tx_count=chain.get("tx_count"), funded_txo_count=chain.get("funded_txo_count"), spent_txo_count=chain.get("spent_txo_count"))
    result["mempool"] = {"funded_txo_count": mem.get("funded_txo_count"), "funded_txo_sum_btc": (mem.get("funded_txo_sum") or 0) / 1e8, "spent_txo_count": mem.get("spent_txo_count"), "spent_txo_sum_btc": (mem.get("spent_txo_sum") or 0) / 1e8, "tx_count": mem.get("tx_count")}
    tip = None
    try:
        s, body, h, u = fetch(f"{used}/blocks/tip/height", timeout=7)
        tip = int(str(body).strip())
    except Exception:
        tip = None
    result["tip_height"] = tip
    txs = []
    try:
        s, d = jget(f"{used}/address/{addr}/txs", timeout=12)
        if isinstance(d, list):
            txs = d
        else:
            result["errors"].append(f"BTC tx list unavailable (HTTP {s}; very active addresses can time out)")
    except Exception as e:
        result["errors"].append(f"BTC tx list: {e}")
    rows = []
    times = []
    for t in txs[:15]:
        vin_sum = sum(((v.get("prevout") or {}).get("value") or 0) for v in (t.get("vin") or []) if (v.get("prevout") or {}).get("scriptpubkey_address") == addr)
        vout_sum = sum((v.get("value") or 0) for v in (t.get("vout") or []) if v.get("scriptpubkey_address") == addr)
        net = (vout_sum - vin_sum) / 1e8
        direction = "IN" if net > 0 else "OUT" if net < 0 else "SELF/0"
        status = t.get("status") or {}
        height = status.get("block_height")
        conf = (tip - height + 1) if tip and height else 0 if not status.get("confirmed") else None
        when = _fmt_ts(status.get("block_time"))
        if status.get("block_time"):
            times.append(status["block_time"])
        rows.append({"txid": t.get("txid"), "direction": direction, "net_btc": net, "received_btc": vout_sum / 1e8, "spent_btc": vin_sum / 1e8, "fee_btc": (t.get("fee") or 0) / 1e8, "confirmations": conf, "block_height": height, "time": when, "timestamp": status.get("block_time"), "inputs": len(t.get("vin") or []), "outputs": len(t.get("vout") or [])})
    result["recent_txs"] = rows
    result["tx_sample_size"] = len(txs)
    if times:
        result["first_activity_sampled"] = _fmt_ts(min(times))
        result["last_activity"] = _fmt_ts(max(times))
        result["first_timestamp_sampled"] = min(times)
        result["last_timestamp"] = max(times)
    utxos = []
    try:
        s, d = jget(f"{used}/address/{addr}/utxo", timeout=12)
        if isinstance(d, list):
            utxos = sorted(d, key=lambda x: x.get("value") or 0, reverse=True)
        else:
            result["errors"].append(f"BTC UTXO list unavailable (HTTP {s}; count derived from funded minus spent outputs)")
    except Exception as e:
        result["errors"].append(f"BTC UTXO list: {e}")
    result["utxo_count"] = len(utxos) if utxos else max(0, (chain.get("funded_txo_count") or 0) - (chain.get("spent_txo_count") or 0))
    result["largest_utxos"] = [{"txid": x.get("txid"), "vout": x.get("vout"), "value_btc": (x.get("value") or 0) / 1e8, "confirmed": (x.get("status") or {}).get("confirmed"), "block_height": (x.get("status") or {}).get("block_height")} for x in utxos[:10]]
    if utxos:
        result["largest_utxo_btc"] = (utxos[0].get("value") or 0) / 1e8
        result["dust_utxos_under_1000_sat"] = sum(1 for x in utxos if (x.get("value") or 0) < 1000)

def _ens_reverse(addr, rpc):
    try:
        node = b"\x00" * 32
        for label in reversed((addr[2:].lower() + ".addr.reverse").split(".")):
            node = _keccak256(node + _keccak256(label.encode()))
        registry = "0x00000000000C2E074eC69A0dFb2997BA6C7d2e1e"
        res, err = _rpc(rpc, "eth_call", [{"to": registry, "data": "0x0178b8bf" + node.hex()}, "latest"], timeout=6)
        if not res or len(res) < 66:
            return None
        resolver = "0x" + res[-40:]
        if int(resolver, 16) == 0:
            return None
        res2, err2 = _rpc(rpc, "eth_call", [{"to": resolver, "data": "0x691f3431" + node.hex()}, "latest"], timeout=6)
        if not res2 or len(res2) < 130:
            return None
        raw = bytes.fromhex(res2[2:])
        length = int.from_bytes(raw[32:64], "big")
        name = raw[64:64 + length].decode("utf-8", "ignore").strip()
        return name or None
    except Exception:
        return None

def _eth(addr, result):
    rpcs = ["https://cloudflare-eth.com", "https://ethereum-rpc.publicnode.com", "https://rpc.mevblocker.io", "https://eth.llamarpc.com"]
    used = None
    for rpc in rpcs:
        bal, err = _rpc(rpc, "eth_getBalance", [addr, "latest"], timeout=8)
        if bal is not None:
            used = rpc
            try:
                result["balance"] = int(bal, 16) / 1e18
                result["balance_wei"] = int(bal, 16)
            except Exception:
                result["balance"] = None
            break
        result["errors"].append(f"ETH RPC {rpc}: {err}")
    if used:
        result["source"] = used
        nonce, err = _rpc(used, "eth_getTransactionCount", [addr, "latest"], timeout=7)
        if nonce is not None:
            try:
                result["nonce_tx_count"] = int(nonce, 16)
            except Exception:
                pass
        code, err = _rpc(used, "eth_getCode", [addr, "latest"], timeout=7)
        if code is not None:
            result["is_contract"] = code not in ("0x", "0x0", "")
            result["code_bytes"] = max(0, (len(code) - 2) // 2)
        ens = _ens_reverse(addr, used)
        if ens:
            result["ens_reverse"] = ens
    try:
        s, d = jget(f"https://eth.blockscout.com/api/v2/addresses/{addr}", timeout=6)
        if s == 200 and isinstance(d, dict):
            result["blockscout"] = {"is_contract": d.get("is_contract"), "name": d.get("name"), "ens_domain_name": d.get("ens_domain_name"), "coin_balance": d.get("coin_balance"), "exchange_rate": d.get("exchange_rate"), "has_tokens": d.get("has_tokens"), "has_token_transfers": d.get("has_token_transfers")}
            if d.get("ens_domain_name") and not result.get("ens_reverse"):
                result["ens_reverse"] = d["ens_domain_name"]
            if result.get("is_contract") is None and d.get("is_contract") is not None:
                result["is_contract"] = d["is_contract"]
        else:
            result["errors"].append(f"Blockscout address HTTP {s}")
    except Exception as e:
        result["errors"].append(f"Blockscout address: {e}")
    try:
        s, d = jget(f"https://eth.blockscout.com/api/v2/addresses/{addr}/transactions", timeout=6)
        items = (d or {}).get("items") if isinstance(d, dict) else None
        if isinstance(items, list):
            rows = []
            times = []
            for t in items[:12]:
                frm = ((t.get("from") or {}).get("hash") or "").lower()
                to = ((t.get("to") or {}).get("hash") or "").lower()
                try:
                    value = int(t.get("value") or 0) / 1e18
                except Exception:
                    value = 0
                direction = "OUT" if frm == addr.lower() and to != addr.lower() else "IN" if to == addr.lower() and frm != addr.lower() else "SELF"
                ts = t.get("timestamp")
                rows.append({"hash": t.get("hash"), "direction": direction, "value_eth": value, "from": frm, "to": to, "fee_eth": (int(((t.get("fee") or {}).get("value") or 0)) / 1e18) if str(((t.get("fee") or {}).get("value") or "0")).isdigit() else None, "block": t.get("block_number") or t.get("block"), "time": ts, "status": t.get("status"), "method": t.get("method")})
                if ts:
                    try:
                        times.append(int(datetime.fromisoformat(str(ts).replace("Z", "+00:00")).timestamp()))
                    except Exception:
                        pass
            result["recent_txs"] = rows
            if times:
                result["last_timestamp"] = max(times)
                result["first_timestamp_sampled"] = min(times)
                result["last_activity"] = _fmt_ts(max(times))
                result["first_activity_sampled"] = _fmt_ts(min(times))
        else:
            result["errors"].append(f"Blockscout txs HTTP {s}")
    except Exception as e:
        result["errors"].append(f"Blockscout txs: {e}")
    try:
        s, d = jget(f"https://eth.blockscout.com/api/v2/addresses/{addr}/token-balances", timeout=6)
        if s == 200 and isinstance(d, list):
            tokens = []
            for item in d[:40]:
                tok = item.get("token") or {}
                try:
                    dec = int(tok.get("decimals") or 18)
                    amount = int(item.get("value") or 0) / (10 ** dec)
                except Exception:
                    amount = None
                tokens.append({"symbol": tok.get("symbol"), "name": tok.get("name"), "amount": amount, "contract": tok.get("address_hash") or tok.get("address"), "type": tok.get("type")})
            tokens.sort(key=lambda x: x["amount"] or 0, reverse=True)
            result["token_balances"] = tokens[:15]
            result["token_count_sampled"] = len(d)
    except Exception as e:
        result["errors"].append(f"Blockscout tokens: {e}")

def _blockcypher(addr, result, chain):
    slug = chain.lower()
    try:
        s, d = jget(f"https://api.blockcypher.com/v1/{slug}/main/addrs/{addr}", timeout=10)
        if s != 200 or not isinstance(d, dict):
            result["errors"].append(f"BlockCypher HTTP {s}: {str(d)[:120]}")
            return
        result["source"] = "BlockCypher"
        result.update(balance=(d.get("balance") or 0) / 1e8, unconfirmed_balance=(d.get("unconfirmed_balance") or 0) / 1e8, final_balance=(d.get("final_balance") or 0) / 1e8, total_received=(d.get("total_received") or 0) / 1e8, total_sent=(d.get("total_sent") or 0) / 1e8, tx_count=d.get("n_tx"), unconfirmed_tx_count=d.get("unconfirmed_n_tx"))
        rows = []
        times = []
        for t in (d.get("txrefs") or [])[:15]:
            direction = "IN" if t.get("tx_input_n") == -1 else "OUT"
            value = (t.get("value") or 0) / 1e8
            when = t.get("confirmed") or t.get("received")
            rows.append({"txid": t.get("tx_hash"), "direction": direction, "value": value, "net": value if direction == "IN" else -value, "confirmations": t.get("confirmations"), "block_height": t.get("block_height"), "time": when, "double_spend": t.get("double_spend")})
            if when:
                try:
                    times.append(int(datetime.fromisoformat(str(when).replace("Z", "+00:00")).timestamp()))
                except Exception:
                    pass
        result["recent_txs"] = rows
        if times:
            result["last_timestamp"] = max(times)
            result["first_timestamp_sampled"] = min(times)
            result["last_activity"] = _fmt_ts(max(times))
            result["first_activity_sampled"] = _fmt_ts(min(times))
    except Exception as e:
        result["errors"].append(f"BlockCypher: {e}")

def _tron(addr, result):
    got = False
    try:
        s, d = jget("https://apilist.tronscanapi.com/api/account?address=" + urllib.parse.quote(addr), timeout=8)
        if s == 200 and isinstance(d, dict) and (d.get("address") or d.get("balance") is not None):
            result["source"] = "Tronscan API"
            result["balance"] = (d.get("balance") or 0) / 1e6
            result["tx_count"] = d.get("totalTransactionCount") or d.get("transactions")
            result["account_name"] = d.get("name") or d.get("account_name")
            result["frozen"] = d.get("frozen")
            tokens = []
            for tok in (d.get("trc20token_balances") or d.get("tokens") or [])[:15]:
                if isinstance(tok, dict):
                    tokens.append({"symbol": tok.get("tokenAbbr") or tok.get("symbol"), "name": tok.get("tokenName") or tok.get("name"), "balance_raw": tok.get("balance"), "contract": tok.get("tokenId") or tok.get("contract")})
            if tokens:
                result["token_balances"] = tokens
            got = True
        else:
            result["errors"].append(f"Tronscan HTTP {s}")
    except Exception as e:
        result["errors"].append(f"Tronscan: {e}")
    if not got:
        try:
            s, d = jget(f"https://api.trongrid.io/v1/accounts/{addr}", timeout=8)
            rows = (d or {}).get("data") if isinstance(d, dict) else None
            if rows:
                row = rows[0]
                result["source"] = "TronGrid"
                result["balance"] = (row.get("balance") or 0) / 1e6
                result["create_time"] = _fmt_ts((row.get("create_time") or 0) / 1000) if row.get("create_time") else None
                result["trc20_raw"] = row.get("trc20")
                got = True
            else:
                result["errors"].append(f"TronGrid HTTP {s}, no account row (may be unactivated)")
        except Exception as e:
            result["errors"].append(f"TronGrid: {e}")

def _sol(addr, result):
    rpcs = ["https://api.mainnet-beta.solana.com", "https://solana-rpc.publicnode.com"]
    used = None
    for rpc in rpcs:
        bal, err = _rpc(rpc, "getBalance", [addr], timeout=8)
        if isinstance(bal, dict) and bal.get("value") is not None:
            used = rpc
            result["balance"] = bal["value"] / 1e9
            result["slot"] = (bal.get("context") or {}).get("slot")
            break
        result["errors"].append(f"SOL RPC {rpc}: {err}")
    if not used:
        return
    result["source"] = used
    sigs, err = _rpc(used, "getSignaturesForAddress", [addr, {"limit": 12}], timeout=8)
    if isinstance(sigs, list):
        rows = []
        times = []
        for t in sigs:
            rows.append({"signature": t.get("signature"), "slot": t.get("slot"), "time": _fmt_ts(t.get("blockTime")), "timestamp": t.get("blockTime"), "err": t.get("err"), "memo": t.get("memo"), "confirmation_status": t.get("confirmationStatus")})
            if t.get("blockTime"):
                times.append(t["blockTime"])
        result["recent_txs"] = rows
        result["tx_sample_size"] = len(rows)
        if times:
            result["last_timestamp"] = max(times)
            result["first_timestamp_sampled"] = min(times)
            result["last_activity"] = _fmt_ts(max(times))
            result["first_activity_sampled"] = _fmt_ts(min(times))
    acct, err = _rpc(used, "getAccountInfo", [addr, {"encoding": "base64"}], timeout=8)
    if isinstance(acct, dict):
        value = acct.get("value")
        if value:
            result["account"] = {"owner_program": value.get("owner"), "executable": value.get("executable"), "lamports": value.get("lamports"), "rent_epoch": value.get("rentEpoch")}
            result["is_program"] = bool(value.get("executable"))
        else:
            result["account"] = None
            result["notes"].append("No Solana account data (unfunded / never used)")

def _xrp(addr, result):
    rpcs = ["https://xrplcluster.com/", "https://s1.ripple.com:51234/"]
    used = None
    for rpc in rpcs:
        res, err = _rpc(rpc, "account_info", [{"account": addr, "ledger_index": "validated"}], timeout=8)
        acct = (res or {}).get("account_data") if isinstance(res, dict) else None
        if acct:
            used = rpc
            result["source"] = rpc
            result["balance"] = int(acct.get("Balance") or 0) / 1e6
            result["sequence"] = acct.get("Sequence")
            result["owner_count"] = acct.get("OwnerCount")
            result["flags"] = acct.get("Flags")
            result["previous_txn_id"] = acct.get("PreviousTxnID")
            result["previous_txn_ledger"] = acct.get("PreviousTxnLgrSeq")
            break
        result["errors"].append(f"XRPL {rpc}: {err or 'account not found (unfunded accounts do not exist on XRPL)'}")
    if used:
        res, err = _rpc(used, "account_tx", [{"account": addr, "limit": 10, "ledger_index_min": -1, "ledger_index_max": -1}], timeout=9)
        txs = (res or {}).get("transactions") if isinstance(res, dict) else None
        if isinstance(txs, list):
            rows = []
            for item in txs:
                tx = item.get("tx") or item.get("tx_json") or {}
                amount = tx.get("Amount")
                rows.append({"hash": tx.get("hash"), "type": tx.get("TransactionType"), "account": tx.get("Account"), "destination": tx.get("Destination"), "amount_drops": amount if isinstance(amount, str) else None, "fee_drops": tx.get("Fee"), "ledger_index": tx.get("ledger_index") or item.get("ledger_index"), "validated": item.get("validated")})
            result["recent_txs"] = rows

def _analysis(addr, result):
    chain = result.get("chain")
    bal = result.get("balance")
    price = (result.get("price") or {}).get("usd")
    hints = []
    label = KNOWN.get(addr) or KNOWN.get(addr.lower())
    if label:
        result["known_label"] = label
        hints.append("Known label: " + label)
    if re.fullmatch(r"0x0{36}[0-9a-fA-F]{4}", addr):
        hints.append("Near-zero ETH address pattern: likely burn / placeholder / precompile-style, not a normal wallet")
    if bal is not None and price:
        usd = bal * price
        result["balance_usd"] = usd
        tier = "mega-whale (>$100M)" if usd >= 100_000_000 else "whale ($10M-$100M)" if usd >= 10_000_000 else "large holder ($1M-$10M)" if usd >= 1_000_000 else "substantial ($100k-$1M)" if usd >= 100_000 else "retail ($1k-$100k)" if usd >= 1_000 else "small (<$1k)" if usd > 0 else "empty"
        result["whale_tier"] = tier
        hints.append(f"Whale tier by balance value: {tier}")
    if bal:
        for unit in (1000, 100, 10, 1, 0.5, 0.1):
            if bal >= unit and abs(bal / unit - round(bal / unit)) < 0.0005:
                hints.append(f"Round-number balance hint: balance is (near) an exact multiple of {unit} {chain} — often exchange / treasury / deliberate transfer")
                break
        frac = bal - int(bal)
        if bal >= 1 and frac < 0.000001:
            hints.append("Balance is an exact whole number of coins")
    last = result.get("last_timestamp")
    first = result.get("first_timestamp_sampled")
    if last:
        days = (time.time() - last) / 86400
        result["dormancy_days"] = round(days, 1)
        hints.append(f"Dormancy: last sampled activity {days:.1f} days ago" + (" — long-dormant coins, notable if they move" if days > 365 else " — recently active" if days < 30 else ""))
    if first and last and last > first:
        span = (last - first) / 86400
        result["activity_span_days_sampled"] = round(span, 1)
        hints.append(f"Sampled activity span: {span:.1f} days (recent-tx sample only, not full history)")
    if result.get("tx_count") == 0 or (bal == 0 and not result.get("recent_txs")):
        hints.append("No on-chain activity found: unused, unactivated, or wrong-network address")
    if result.get("is_contract"):
        hints.append("Address holds contract code: interactions are program calls, not a plain wallet")
    if chain in ("BTC", "LTC", "DOGE"):
        hints.append("Clustering caution: common-input-ownership heuristic can link addresses spent together, but CoinJoin / PayJoin / exchange batching breaks it — never treat a cluster as proof of one owner")
        hints.append("Change-address and round-payment heuristics are probabilistic; corroborate with explorer labels before attributing")
    if chain == "ETH":
        hints.append("Account-model chain: nonce shows outgoing tx count; token/NFT activity may exist even with low ETH balance")
    result["analysis"] = hints
    result["explorer_links"] = {name: url.format(a=addr) for name, url in EXPLORERS.get(chain, [])}
    result["qr_code_url"] = "https://api.qrserver.com/v1/create-qr-code/?size=240x240&data=" + urllib.parse.quote(addr, safe="")

def crypto(addr):
    addr = str(addr).strip()
    section("Crypto OSINT — " + addr)
    warn("Public blockchain data only. An address is not an identity; labels are heuristics, verify before attributing.")
    det = _detect(addr)
    result = dict(det)
    result["errors"] = []
    result["notes"] = list(det.get("notes") or [])
    rows = [("Chain", det.get("chain") or "unknown"), ("Valid format", "yes" if det.get("valid") else "NO"), ("Checksum", "verified" if det.get("checksum_valid") is True else "FAILED" if det.get("checksum_valid") is False else "n/a (no checksum in format)"), ("Address type", det.get("address_type"))]
    if det.get("checksummed"):
        rows.append(("EIP-55 checksummed form", det["checksummed"]))
    if det.get("encoding"):
        rows.append(("Encoding", f"{det['encoding']} hrp={det.get('hrp')} witness v{det.get('witness_version')} program {det.get('program_bytes')} bytes"))
    if det.get("hex_address"):
        rows.append(("Hex form", det["hex_address"]))
    panel("Address validation", rows)
    for note in result["notes"]:
        info(note)
    if not det.get("chain"):
        bad("Unrecognized address format (BTC / ETH / LTC / DOGE / TRX / SOL / XRP supported)")
        return result
    if not det.get("valid"):
        bad("Checksum/format validation failed — on-chain lookups skipped to avoid querying a typo")
        _analysis(addr, result)
        panel("Explorer links", list(result["explorer_links"].items()) + [("QR code", result["qr_code_url"])])
        return result
    chain = det["chain"]
    try:
        if chain == "BTC":
            _btc(addr, result)
        elif chain == "ETH":
            _eth(addr, result)
        elif chain in ("LTC", "DOGE"):
            _blockcypher(addr, result, chain)
        elif chain == "TRX":
            _tron(addr, result)
        elif chain == "SOL":
            _sol(addr, result)
        elif chain == "XRP":
            _xrp(addr, result)
    except Exception as e:
        result["errors"].append(f"On-chain lookup crashed safely: {e}")
    try:
        price = _price(chain)
        if price:
            result["price"] = price
    except Exception as e:
        result["errors"].append(f"Price lookup: {e}")
    _analysis(addr, result)
    bal = result.get("balance")
    money = [("Balance", f"{bal:.8f} {chain}" if isinstance(bal, (int, float)) else "unavailable")]
    if result.get("balance_usd") is not None:
        money.append(("Balance value", f"${result['balance_usd']:,.2f} USD"))
    if result.get("price"):
        p = result["price"]
        money.append((f"{chain} price", f"${p['usd']:,.4f} via {p['source']}" + (f" ({p['change_24h']:+.2f}% 24h)" if isinstance(p.get("change_24h"), (int, float)) else "")))
    for key, label in (("total_received", "Total received"), ("total_sent", "Total sent"), ("unconfirmed_balance", "Unconfirmed balance"), ("final_balance", "Final balance incl. unconfirmed")):
        if result.get(key) is not None:
            money.append((label, f"{result[key]:.8f} {chain}"))
    for key, label in (("tx_count", "Transaction count"), ("nonce_tx_count", "Nonce (outgoing tx count)"), ("funded_txo_count", "Funded outputs"), ("spent_txo_count", "Spent outputs"), ("utxo_count", "Current UTXOs"), ("unconfirmed_tx_count", "Unconfirmed txs"), ("sequence", "XRPL sequence"), ("owner_count", "XRPL owned objects"), ("slot", "Solana slot")):
        if result.get(key) is not None:
            money.append((label, result[key]))
    if result.get("mempool"):
        m = result["mempool"]
        money.append(("Mempool pending", f"{m.get('tx_count')} txs, in {m.get('funded_txo_sum_btc'):.8f} / out {m.get('spent_txo_sum_btc'):.8f} {chain}"))
    if result.get("is_contract") is not None:
        money.append(("Contract code", f"yes ({result.get('code_bytes')} bytes)" if result["is_contract"] else "no (plain account)"))
    if result.get("is_program") is not None:
        money.append(("Executable program", "yes" if result["is_program"] else "no"))
    if result.get("ens_reverse"):
        money.append(("ENS reverse name", result["ens_reverse"]))
    if result.get("account_name"):
        money.append(("Account name", result["account_name"]))
    if result.get("first_activity_sampled"):
        money.append(("First activity (sampled)", result["first_activity_sampled"]))
    if result.get("last_activity"):
        money.append(("Last activity", result["last_activity"]))
    if result.get("source"):
        money.append(("Data source", result["source"]))
    panel("On-chain summary", money)
    if result.get("largest_utxos"):
        print("\n  " + col("Largest UTXOs", "cyan"))
        table(["Value BTC", "Confirmed", "Block", "Outpoint"], [[f"{u['value_btc']:.8f}", str(u["confirmed"]), str(u["block_height"]), f"{(u['txid'] or '')[:18]}...:{u['vout']}"] for u in result["largest_utxos"]])
        if result.get("dust_utxos_under_1000_sat"):
            warn(f"{result['dust_utxos_under_1000_sat']} dust UTXOs under 1000 sat (possible dusting / tracking attempt)")
    if result.get("recent_txs"):
        print("\n  " + col("Recent transactions", "cyan"))
        trows = []
        for t in result["recent_txs"][:12]:
            ident = t.get("txid") or t.get("hash") or t.get("signature") or ""
            amount = t.get("net_btc", t.get("net", t.get("value_eth")))
            amount_s = f"{amount:+.8f}" if isinstance(amount, (int, float)) else str(t.get("amount_drops") or t.get("type") or "")
            fee = t.get("fee_btc", t.get("fee_eth"))
            fee_s = f"{fee:.8f}" if isinstance(fee, (int, float)) else str(t.get("fee_drops") or "")
            trows.append([str(t.get("direction") or t.get("type") or ""), amount_s, fee_s, str(t.get("confirmations") if t.get("confirmations") is not None else ""), str(t.get("time") or "")[:19], str(ident)[:20] + "..."])
        table(["Dir", "Net/value", "Fee", "Conf", "Time", "Tx"], trows)
    if result.get("token_balances"):
        print("\n  " + col("Token balances (sampled)", "cyan"))
        table(["Symbol", "Amount", "Name"], [[str(t.get("symbol") or "?"), f"{t['amount']:,.6f}" if isinstance(t.get("amount"), (int, float)) else str(t.get("balance_raw") or ""), str(t.get("name") or "")[:34]] for t in result["token_balances"][:12]])
    if result.get("analysis"):
        panel("Analysis", [(f"Hint {i + 1}", h) for i, h in enumerate(result["analysis"])])
    panel("Explorer links", list(result["explorer_links"].items()) + [("QR code image", result["qr_code_url"])])
    for err in result["errors"]:
        warn("Source note: " + str(err))
    if bal is not None:
        ok(f"{chain} lookup complete: balance {bal:.8f} {chain}" + (f" (${result['balance_usd']:,.2f})" if result.get("balance_usd") is not None else ""))
    else:
        warn("Balance unavailable from live sources; validation and explorer links above still apply")
    return result
