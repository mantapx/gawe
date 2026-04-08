#!/usr/bin/env python3
# ========================================================
# MULTI-TOOL ALL-IN-ONE v2.2 - FULLY FIXED + CMS SCANNER
# Dummy class diperbaiki + colorama fallback yang benar
# ========================================================

import os
import sys
import time
import socket
import asyncio
import re
import subprocess
import csv
import random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse
from typing import Tuple, Dict

# ==================== LIBRARY & COLOR HANDLING (FIXED) ====================
try:
    import requests as req
    from requests.adapters import HTTPAdapter
    import urllib3
    import warnings
    import aiohttp
    from aiohttp import ClientTimeout
    from colorama import init, Fore, Style
    init(autoreset=True)
    
    # Bersihkan warning SSL secara global
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    warnings.filterwarnings("ignore", category=urllib3.exceptions.InsecureRequestWarning)
except ImportError:
    # FALLBACK WARNA YANG BENAR
    class DummyColor:
        def __getattr__(self, name):
            return ''
    class DummyStyle:
        RESET_ALL = ''
    Fore = DummyColor()
    Style = DummyStyle()

# ==================== KONFIGURASI GLOBAL ====================
MAX_CONCURRENCY = 300
PER_HOST_LIMIT = 8
CHUNK_SIZE = 8192

USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36',
]

# ========================================================
# 1. CSV TO TXT DOMAIN EXTRACTOR
# ========================================================
def run_csv_to_txt():
    print(f"\n{Fore.CYAN}{'='*65}")
    print(f"          CSV → TXT DOMAIN EXTRACTOR v2.1")
    print(f"{'='*65}{Style.RESET_ALL}\n")

    csv_file = input(f"{Fore.YELLOW}[?] Masukkan file CSV : {Style.RESET_ALL}").strip()
    txt_file = input(f"{Fore.YELLOW}[?] Simpan sebagai (default: domains.txt) : {Style.RESET_ALL}").strip() or "domains.txt"

    path = Path(csv_file)
    if not path.exists():
        print(f"{Fore.RED}[!] File '{csv_file}' tidak ditemukan!{Style.RESET_ALL}")
        return

    print(f"{Fore.CYAN}[*] Memproses {path.name}...{Style.RESET_ALL}")
    start = time.time()
    count = total = 0

    with open(path, 'r', encoding='utf-8', errors='ignore') as f_in, \
         open(txt_file, 'w', encoding='utf-8') as f_out:
        
        reader = csv.reader(f_in)
        for row in reader:
            total += 1
            if not row: continue
            domain = row[1].strip() if len(row) >= 2 else row[0].strip()
            if domain and '.' in domain:
                f_out.write(domain.lower() + '\n')
                count += 1
            if total % 50000 == 0:
                print(f"\r{Fore.CYAN}[~] {total:,} baris | {count:,} domain{Style.RESET_ALL}", end='')

    print(f"\n\n{Fore.GREEN}✓ Selesai! {count:,} domain diekstrak dari {total:,} baris.{Style.RESET_ALL}")
    print(f"⏱  Waktu : {time.time() - start:.2f} detik")
    print(f"💾 Tersimpan di : {txt_file}")


# ========================================================
# 2. REAL-TIME DOMAIN TO IP
# ========================================================
async def resolve_single(domain: str, semaphore: asyncio.Semaphore) -> Tuple[str, str, bool]:
    async with semaphore:
        domain = domain.strip().lower()
        if not domain: return "", "", False
        if "://" in domain:
            domain = domain.split("://", 1)[1]
        domain = domain.split("/")[0].split(":")[0]

        try:
            loop = asyncio.get_running_loop()
            ip = await loop.run_in_executor(None, socket.gethostbyname, domain)
            return domain, ip, True
        except socket.gaierror:
            return domain, "DEAD", False
        except Exception:
            return domain, "ERROR", False

async def run_domain_to_ip():
    print(f"\n{Fore.CYAN}{'='*70}\n     REAL-TIME DOMAIN → IP RESOLVER v2.1\n{'='*70}{Style.RESET_ALL}\n")

    file_in = input(f"{Fore.YELLOW}[?] Masukkan list domain : {Style.RESET_ALL}").strip()
    if not Path(file_in).exists():
        print(f"{Fore.RED}[!] File tidak ditemukan!{Style.RESET_ALL}")
        return

    threads = input(f"{Fore.YELLOW}[?] Concurrency (default 150) : {Style.RESET_ALL}").strip()
    max_workers = int(threads) if threads.isdigit() else 150

    output = input(f"{Fore.YELLOW}[?] Simpan IP ke (default: result_ip.txt) : {Style.RESET_ALL}").strip() or "result_ip.txt"

    domains = [line.strip().lower() for line in open(file_in, encoding='utf-8', errors='ignore') if line.strip()]
    domains = list(dict.fromkeys(domains))

    print(f"{Fore.CYAN}[*] {len(domains):,} domain unik | Concurrency: {max_workers}{Style.RESET_ALL}\n")

    start = time.time()
    success, dup, fail = 0, 0, 0
    seen_ips = set()
    semaphore = asyncio.Semaphore(max_workers)

    with open(output, 'w', encoding='utf-8') as f:
        tasks = [resolve_single(d, semaphore) for d in domains]
        for future in asyncio.as_completed(tasks):
            domain, ip, ok = await future
            if ok:
                if ip not in seen_ips:
                    seen_ips.add(ip)
                    print(f"{Fore.GREEN}[+] {domain} → {ip}{Style.RESET_ALL}")
                    f.write(ip + '\n')
                    success += 1
                else:
                    print(f"{Fore.YELLOW}[~] {domain} → {ip} (duplikat){Style.RESET_ALL}")
                    dup += 1
            else:
                print(f"{Fore.RED}[-] {domain} → {ip}{Style.RESET_ALL}")
                fail += 1

    print(f"\n{Fore.GREEN}✓ Selesai dalam {time.time() - start:.2f} detik!{Style.RESET_ALL}")
    print(f"   ✅ IP unik     : {success:,}")
    print(f"   ⏭️  Duplikat    : {dup:,}")
    print(f"   ❌ Gagal       : {fail:,}")
    print(f"   💾 Tersimpan di: {output}")


# ========================================================
# 3. PEMISAH DOMAIN
# ========================================================
def run_pemisah_domain():
    print(f"\n{Fore.CYAN}=== PEMISAH DOMAIN BY EXTENSION v2.1 ==={Style.RESET_ALL}\n")
    input_file = input(f"{Fore.YELLOW}[?] Masukkan file list domain : {Style.RESET_ALL}").strip()
    if not Path(input_file).is_file():
        print(f"{Fore.RED}[!] File tidak ditemukan!{Style.RESET_ALL}")
        return

    output_dir = Path("hasil_pemisah")
    output_dir.mkdir(exist_ok=True)

    multi_tld = {"co.id","go.id","ac.id","or.id","sch.id","net.id","mil.id","web.id","co.uk","ac.uk","gov.uk"}
    handles: Dict[str, object] = {}
    count = 0

    with open(input_file, encoding='utf-8', errors='ignore') as f:
        for line in f:
            domain = line.strip().lower()
            if not domain: continue
            domain = re.sub(r'^https?://', '', domain)
            domain = domain.split('/')[0].split(':')[0]
            if '.' not in domain: continue

            parts = domain.split('.')
            last3 = '.'.join(parts[-3:])
            last2 = '.'.join(parts[-2:])
            ext = last3 if last3 in multi_tld else (last2 if last2 in multi_tld else parts[-1])

            if ext not in handles:
                handles[ext] = open(output_dir / f"{ext}.txt", 'a', encoding='utf-8')

            handles[ext].write(domain + '\n')
            count += 1
            if count % 100000 == 0:
                print(f"\r{Fore.CYAN}✓ {count:,} domain diproses...{Style.RESET_ALL}", end='')

    for h in handles.values():
        h.close()

    print(f"\n\n{Fore.GREEN}✓ Selesai! Total {count:,} domain → folder '{output_dir}'{Style.RESET_ALL}")


# ========================================================
# 4. LINE COUNTER
# ========================================================
def count_lines_in_file(filepath: str) -> int:
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            return sum(1 for _ in f)
    except:
        return 0

def run_penghitung_baris():
    print(f"\n{Fore.CYAN}=== LINE COUNTER v2.1 ==={Style.RESET_ALL}\n")
    path = input(f"{Fore.YELLOW}[*] Masukkan path file/folder : {Style.RESET_ALL}").strip()
    total_lines = file_count = 0
    p = Path(path)

    if p.is_file():
        lines = count_lines_in_file(str(p))
        print(f"{Fore.GREEN}[✓] {p.name} → {lines:,} baris{Style.RESET_ALL}")
        total_lines += lines
        file_count += 1
    elif p.is_dir():
        for file_path in p.rglob("*"):
            if file_path.is_file() and file_path.suffix.lower() in {'.txt','.py','.php','.html','.js','.csv','.json','.xml'}:
                lines = count_lines_in_file(str(file_path))
                print(f"   {file_path.name} → {lines:,} baris")
                total_lines += lines
                file_count += 1
    else:
        print(f"{Fore.RED}[!] Path tidak ditemukan!{Style.RESET_ALL}")
        return

    print(f"\n{Fore.GREEN}✓ Total file  : {file_count:,}")
    print(f"✓ Total baris : {total_lines:,}{Style.RESET_ALL}")


# ========================================================
# 5. REMOVE DUPLICATE
# ========================================================
def run_remove_duplicate():
    print(f"\n{Fore.CYAN}=== REMOVE DUPLICATE v2.1 ==={Style.RESET_ALL}\n")
    input_file = input(f"{Fore.YELLOW}[?] Input file list : {Style.RESET_ALL}").strip()
    if not Path(input_file).is_file():
        print(f"{Fore.RED}[!] File tidak ditemukan!{Style.RESET_ALL}")
        return

    output_file = input(f"{Fore.YELLOW}[?] Output file : {Style.RESET_ALL}").strip() or "unique.txt"
    case_sensitive = input(f"{Fore.YELLOW}[?] Case sensitive? (y/n, default n) : {Style.RESET_ALL}").strip().lower() == 'y'

    print(f"{Fore.CYAN}[*] Menghapus duplikat...{Style.RESET_ALL}")
    seen = set()
    count = removed = 0

    with open(input_file, 'r', encoding='utf-8', errors='ignore') as f_in, \
         open(output_file, 'w', encoding='utf-8') as f_out:
        
        for line in f_in:
            key = line if case_sensitive else line.lower()
            if key not in seen:
                seen.add(key)
                f_out.write(line)
                count += 1
            else:
                removed += 1

    print(f"{Fore.GREEN}✓ Selesai! {count:,} baris unik tersimpan di '{output_file}'")
    print(f"   Duplikat dihapus : {removed:,}{Style.RESET_ALL}")


# ========================================================
# 6. MASS LARAVEL .ENV SCANNER
# ========================================================
def ngenv(raw: str, key: str) -> str:
    try:
        return re.findall(rf"\n{key}=(.*?)\n", raw)[0]
    except:
        return ''

def cek_laravel(host: str):
    try:
        url = host if host.endswith('.env') else f'{host.rstrip("/")}/.env'
        raw = req.get(url, verify=False, timeout=10, allow_redirects=True)
        if 'DB_HOST' not in str(raw.content):
            print(f"{Fore.RED}[-] {url}{Style.RESET_ALL}")
            return

        ttd = raw.text
        flags = []
        if ngenv(ttd, 'DB_USERNAME'): flags.append(f"{Fore.MAGENTA}DB{Style.RESET_ALL}")
        if ngenv(ttd, 'MAIL_USERNAME'): flags.append(f"{Fore.MAGENTA}SMTP{Style.RESET_ALL}")
        if ngenv(ttd, 'AWS_ACCESS_KEY_ID'): flags.append(f"{Fore.MAGENTA}AWS{Style.RESET_ALL}")
        if any(ngenv(ttd, k) for k in ['TWILIO_SID','TWILIO_ACCOUNT_SID']): flags.append(f"{Fore.MAGENTA}TWILIO{Style.RESET_ALL}")
        if ngenv(ttd, 'TELEGRAM_BOT_TOKEN'): flags.append(f"{Fore.MAGENTA}TELEGRAM{Style.RESET_ALL}")

        print(f"{Fore.GREEN}[+] {' '.join(flags)} {url}{Style.RESET_ALL}")
        open('found_env.txt', 'a', encoding='utf-8').write(url + '\n')
    except:
        print(f"{Fore.RED}[-] {url}{Style.RESET_ALL}")

def run_scan_laravel():
    if 'req' not in globals():
        print(f"{Fore.RED}[!] requests belum terinstall. Jalankan menu 9!{Style.RESET_ALL}")
        return
    print(f"\n{Fore.CYAN}=== MASS LARAVEL .ENV SCANNER v2.1 ==={Style.RESET_ALL}\n")
    pth = input(f"{Fore.YELLOW}[?] Filepath list : {Style.RESET_ALL}").strip()
    if not Path(pth).is_file():
        print(f"{Fore.RED}[!] File tidak ditemukan!{Style.RESET_ALL}")
        return
    thd = int(input(f"{Fore.YELLOW}[?] Threads (default 20) : {Style.RESET_ALL}") or 20)
    with open(pth, encoding='utf-8', errors='ignore') as dn:
        lines = dn.readlines()
    with ThreadPoolExecutor(max_workers=thd) as exe:
        for i in lines:
            url = i.strip()
            if not url.startswith(('http://', 'https://')):
                url = 'http://' + url
            exe.submit(cek_laravel, url)
    print(f"\n{Fore.GREEN}✓ Scan selesai! Hasil disimpan di found_env.txt{Style.RESET_ALL}")


# ========================================================
# 7. MASS WORDPRESS DETECTOR
# ========================================================
WP_PATTERNS = (b"wp-content", b"wp-includes", b"wordpress", b'name=\"generator\"', b"api.w.org", b"wp-json")
_host_locks = {}

def host_sem(host: str):
    if host not in _host_locks:
        _host_locks[host] = asyncio.Semaphore(PER_HOST_LIMIT)
    return _host_locks[host]

async def is_wordpress(session, url: str) -> bool:
    for _ in range(2):
        try:
            async with session.get(url, allow_redirects=True, timeout=ClientTimeout(total=10)) as r:
                if "api.w.org" in (r.headers.get("Link") or "").lower():
                    return True
                return b"wp-" in await r.content.read(50000)
        except:
            pass
        url = url.replace("http://", "https://", 1) if url.startswith("http://") else url.replace("https://", "http://", 1)
    return False

async def run_streaming_wp(input_file: str, output_file: str):
    q = asyncio.Queue(maxsize=50000)
    connector = aiohttp.TCPConnector(limit=MAX_CONCURRENCY, ssl=False)
    async with aiohttp.ClientSession(connector=connector) as session:
        tasks = []
        with open(input_file, "rb") as f:
            for line in f:
                s = line.decode("utf-8", errors="ignore").strip()
                if s:
                    tasks.append(asyncio.create_task(is_wordpress(session, s)))
        results = await asyncio.gather(*tasks)
        with open(output_file, "w") as out:
            for i, ok in enumerate(results):
                if ok:
                    out.write(list(open(input_file))[i].strip() + "\n")
    print(f"\n{Fore.GREEN}✓ WordPress Detector selesai! Hasil di '{output_file}'{Style.RESET_ALL}")

def run_scan_wordpress():
    if 'aiohttp' not in globals():
        print(f"{Fore.RED}[!] aiohttp belum terinstall. Jalankan menu 9!{Style.RESET_ALL}")
        return
    print(f"\n{Fore.CYAN}=== MASS WORDPRESS DETECTOR v2.1 ==={Style.RESET_ALL}\n")
    input_file = input(f"{Fore.YELLOW}[*] Masukkan list web : {Style.RESET_ALL}").strip()
    if not Path(input_file).is_file():
        print(f"{Fore.RED}[!] File tidak ditemukan!{Style.RESET_ALL}")
        return
    global _host_locks
    _host_locks = {}
    asyncio.run(run_streaming_wp(input_file, "wordpress.txt"))


# ========================================================
# 8. TEXT FILE SPLITTER
# ========================================================
def run_spliter():
    print(f"\n{Fore.CYAN}=== TEXT FILE SPLITTER v2.1 ==={Style.RESET_ALL}\n")
    path = input(f"{Fore.YELLOW}[*] Masukkan path file .txt : {Style.RESET_ALL}").strip()
    if not Path(path).exists():
        print(f"{Fore.RED}[!] File tidak ditemukan!{Style.RESET_ALL}")
        return
    num_lines = int(input(f"{Fore.YELLOW}[*] Jumlah baris per file : {Style.RESET_ALL}").strip())
    p = Path(path)
    lines = p.read_text(encoding='utf-8', errors='ignore').splitlines(keepends=True)
    output_dir = Path(f"{p.stem}_split")
    output_dir.mkdir(exist_ok=True)
    for i in range(0, len(lines), num_lines):
        part = lines[i:i + num_lines]
        (output_dir / f"{p.stem}_part{(i // num_lines) + 1}.txt").write_text(''.join(part), encoding='utf-8')
    print(f"\n{Fore.GREEN}✓ Selesai! File disimpan di folder '{output_dir}'{Style.RESET_ALL}")


# ========================================================
# 9. INSTALL LIBRARY
# ========================================================
def install_requirements():
    print(f"\n{Fore.CYAN}{'='*55}")
    print("         INSTALL LIBRARY OTOMATIS")
    print(f"{'='*55}{Style.RESET_ALL}")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "aiohttp", "requests", "colorama"])
        print(f"{Fore.GREEN}✓ Semua library berhasil diinstall!{Style.RESET_ALL}")
    except Exception as e:
        print(f"{Fore.RED}[!] Error: {e}{Style.RESET_ALL}")


# ========================================================
# 10. REAL-TIME DOMAIN TO IP + CMS SCANNER (WP & LARAVEL)
# ========================================================
def detect_cms_ip3(headers, body):
    body_lower = body.lower()
    set_cookie = headers.get('Set-Cookie', '').lower()
    powered_by = headers.get('X-Powered-By', '').lower()

    is_cf = any(x in str(headers).lower() for x in ['cloudflare', 'cf-ray', 'cf-cache-status'])

    # ==================== LARAVEL - AKURASI TINGGI ====================
    laravel_score = 0
    if 'laravel_session' in set_cookie: laravel_score += 2
    if 'xsrf-token' in set_cookie: laravel_score += 2
    if 'laravel' in powered_by: laravel_score += 1
    if 'name="csrf-token"' in body_lower: laravel_score += 2
    if 'csrf-token' in body_lower: laravel_score += 1
    if 'laravel/framework' in body_lower: laravel_score += 1
    
    if laravel_score >= 3:
        return "laravel", is_cf

    # ==================== WORDPRESS ====================
    wp_sign = [
        'name="generator" content="WordPress',
        'wp-content/themes',
        'wp-content/plugins',
        'wp-includes',
        '/wp-json/wp/v2/',
        'api.w.org',
        'X-Pingback' in headers,
    ]
    if any(sig in body_lower if isinstance(sig, str) else sig for sig in wp_sign):
        return "wordpress", is_cf

    return "unknown", is_cf

def check_cms_ip3(domain, session):
    urls = [f"https://{domain}"]
    headers = {'User-Agent': random.choice(USER_AGENTS)}
    for url in urls:
        try:
            r = session.get(url, headers=headers, timeout=5, allow_redirects=True, verify=False)
            body = r.text[:10000]
            return detect_cms_ip3(r.headers, body)
        except:
            continue
    return "unknown", False

def resolve_domain_ip3(domain, session):
    domain = domain.strip().lower()
    if not domain:
        return None

    if "://" in domain:
        domain = domain.split("://")[1]
    domain = domain.split("/")[0]

    try:
        ip = socket.gethostbyname(domain)
        cms, is_cf = check_cms_ip3(domain, session)
        return domain, ip, cms, is_cf
    except:
        return domain, "DEAD", None, False

def run_mass_scanner_ip_cms():
    if 'req' not in globals():
        print(f"{Fore.RED}[!] requests belum terinstall. Jalankan menu 9!{Style.RESET_ALL}")
        return

    print(f"\n{Fore.CYAN}{'='*60}")
    print("      REAL-TIME DOMAIN TO IP + CMS (WP & LARAVEL)")
    print(f"{'='*60}{Style.RESET_ALL}\n")
    print(f"{Fore.CYAN}⚠️  VPS 1GB RAM - Thread bebas (gunakan dengan bijak){Style.RESET_ALL}\n")

    file_list = input(f"{Fore.YELLOW}Masukan list domain : {Style.RESET_ALL}")
    if not os.path.exists(file_list):
        print(f"{Fore.RED}[!] File '{file_list}' tidak ditemukan.{Style.RESET_ALL}")
        return

    thread_input = input(f"{Fore.YELLOW}Masukan thread (default 6) : {Style.RESET_ALL}")
    max_workers = int(thread_input) if thread_input.isdigit() else 6

    if max_workers > 20:
        print(f"{Fore.YELLOW}[!] Warning: Thread {max_workers} cukup tinggi untuk VPS 1GB RAM.{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}[!] Bisa menyebabkan VPS hang / mati. Lanjut? (y/n): {Style.RESET_ALL}", end="")
        if input().lower() != "y":
            print(f"{Fore.CYAN}[*] Dibatalkan.{Style.RESET_ALL}")
            return

    with open(file_list, 'r', encoding='utf-8') as f:
        domains = list(set(line.strip().lower() for line in f if line.strip()))

    print(f"\n{Fore.GREEN}[+] Total domain : {len(domains)}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}[+] Thread       : {max_workers}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}[*] Scanning mulai (akurasi tinggi + thread custom)...{Style.RESET_ALL}\n")
    print("-" * 70)

    start_time = time.time()
    wp_count = lv_count = failed = duplikat = 0
    seen_ips = set()

    session = req.Session()
    session.mount('https://', HTTPAdapter(pool_connections=10, pool_maxsize=10, max_retries=1))
    session.mount('http://', HTTPAdapter(pool_connections=10, pool_maxsize=10, max_retries=1))

    os.makedirs("results", exist_ok=True)
    f_wp = open("results/wordpress_ips.txt", 'w', encoding='utf-8')
    f_lv = open("results/laravel_ips.txt", 'w', encoding='utf-8')

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_domain = {executor.submit(resolve_domain_ip3, dom, session): dom for dom in domains}
        
        for future in as_completed(future_to_domain):
            result = future.result()
            if not result:
                continue

            domain, ip, cms, is_cf = result

            if ip == "DEAD" or not isinstance(ip, str) or not ip[0].isdigit():
                print(f"{Fore.RED}[-] {domain} → DEAD{Style.RESET_ALL}")
                failed += 1
                continue

            if ip in seen_ips:
                duplikat += 1
                continue
            seen_ips.add(ip)

            if cms == "wordpress":
                print(f"{Fore.BLUE}[WP] {domain} → {ip}{Style.RESET_ALL}")
                f_wp.write(ip + "\n")
                f_wp.flush()
                wp_count += 1
            elif cms == "laravel":
                print(f"{Fore.MAGENTA}[LV] {domain} → {ip}{Style.RESET_ALL}")
                f_lv.write(ip + "\n")
                f_lv.flush()
                lv_count += 1
            else:
                print(f"{Fore.YELLOW}[~] {domain} → {ip} (unknown){Style.RESET_ALL}")

    f_wp.close()
    f_lv.close()

    duration = round(time.time() - start_time, 2)
    print(f"\n{Fore.CYAN}╔════════════════════ HASIL SCAN ════════════════════╗{Style.RESET_ALL}")
    print(f"{Fore.GREEN}[+] WordPress     : {wp_count}{Style.RESET_ALL}")
    print(f"{Fore.MAGENTA}[+] Laravel       : {lv_count}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}[~] Duplikat IP   : {duplikat}{Style.RESET_ALL}")
    print(f"{Fore.RED}[-] Gagal         : {failed}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}[⏱] Waktu         : {duration} detik{Style.RESET_ALL}")
    print(f"\n{Fore.GREEN}[+] Hasil disimpan di folder 'results/'{Style.RESET_ALL}")


# ========================================================
# MENU UTAMA
# ========================================================
def main_menu():
    while True:
        print(f"\n{Fore.CYAN}{'='*65}")
        print(f"         MULTI-TOOL ALL-IN-ONE v2.2")
        print(f"{'='*65}{Style.RESET_ALL}")
        print(f"  {Fore.GREEN}1{Style.RESET_ALL}. CSV → TXT Domain Extractor")
        print(f"  {Fore.GREEN}2{Style.RESET_ALL}. Real-Time Domain → IP")
        print(f"  {Fore.GREEN}3{Style.RESET_ALL}. Pemisah Domain by Extension")
        print(f"  {Fore.GREEN}4{Style.RESET_ALL}. Line Counter")
        print(f"  {Fore.GREEN}5{Style.RESET_ALL}. Remove Duplicate")
        print(f"  {Fore.GREEN}6{Style.RESET_ALL}. Mass Laravel .env Scanner")
        print(f"  {Fore.GREEN}7{Style.RESET_ALL}. Mass WordPress Detector")
        print(f"  {Fore.GREEN}8{Style.RESET_ALL}. Text File Splitter")
        print(f"  {Fore.GREEN}9{Style.RESET_ALL}. Install Library Otomatis")
        print(f"  {Fore.GREEN}10{Style.RESET_ALL}. Mass Scanner IP WordPress & Laravel {Fore.YELLOW}(Baru){Style.RESET_ALL}")
        print(f"  {Fore.RED}0{Style.RESET_ALL}. Keluar")
        print(f"{'='*65}")

        pilihan = input(f"{Fore.YELLOW}[?] Pilih menu : {Style.RESET_ALL}").strip()

        if pilihan == '1': run_csv_to_txt()
        elif pilihan == '2': asyncio.run(run_domain_to_ip())
        elif pilihan == '3': run_pemisah_domain()
        elif pilihan == '4': run_penghitung_baris()
        elif pilihan == '5': run_remove_duplicate()
        elif pilihan == '6': run_scan_laravel()
        elif pilihan == '7': run_scan_wordpress()
        elif pilihan == '8': run_spliter()
        elif pilihan == '9': install_requirements()
        elif pilihan == '10': run_mass_scanner_ip_cms()
        elif pilihan == '0':
            print(f"\n{Fore.GREEN}[*] Terima kasih telah menggunakan Multi-Tool v2.2!{Style.RESET_ALL}\n")
            sys.exit(0)
        else:
            print(f"{Fore.RED}[!] Pilihan tidak valid!{Style.RESET_ALL}")

        if pilihan != '0':
            kembali = input(f"\n{Fore.YELLOW}[?] Kembali ke menu utama? (y/n) : {Style.RESET_ALL}").strip().lower()
            if kembali == 'n':
                print(f"\n{Fore.GREEN}[*] Sampai jumpa!{Style.RESET_ALL}\n")
                sys.exit(0)


if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        print(f"\n\n{Fore.RED}[!] Program dihentikan paksa (Ctrl+C).{Style.RESET_ALL}")
        sys.exit(0)