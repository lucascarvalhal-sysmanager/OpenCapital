"""
Assets Extractor V2 — Multi-servidor com failover Cedro → BigQuery
B3 (delay): cd302 → failover cd102
Forex/Moedas (RT): datafeed1 → failover datafeed2
Tabela destino: market_candles_1m_v2
"""
import socket
import time
import threading
from datetime import datetime, timedelta
from google.cloud import bigquery
from dotenv import load_dotenv
import os

load_dotenv()

# ================= CONFIGURAÇÕES =================
BQ_PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT")
BQ_DATASET = os.getenv("CEDRO_DATASET")
BQ_TABLE = os.getenv("CEDRO_TABLE")
TABLE_ID = f"{BQ_PROJECT_ID}.{BQ_DATASET}.{BQ_TABLE}"

# ================= SERVIDORES COM FAILOVER =================
SERVIDORES = [
    {
        "nome": "B3",
        "hosts": [os.getenv("CEDRO_B3_HOST", "cd302.cedrotech.com"), os.getenv("CEDRO_B3_FAILOVER", "cd102.cedrotech.com")],
        "port": 81,
        "user": os.getenv("CEDRO_B3_USER"),
        "pass": os.getenv("CEDRO_B3_PASS"),
        "ativos": [
            # Ações BOV
            "PETR4", "PETR3", "VALE3", "ITUB4", "BBDC4", "BBAS3", "ABEV3", "WEGE3",
            "RENT3", "SUZB3", "GGBR4", "CSNA3", "CMIN3", "BPAC11", "B3SA3", "ITSA4",
            "VIVT3", "LREN3", "HAPV3", "RDOR3", "PRIO3", "RADL3", "RAIL3", "TOTS3",
            "SBSP3", "CPLE6", "CMIG4", "TAEE11", "UGPA3", "KLBN11", "SANB11", "FLRY3",
            "MULT3", "MRFG3", "CYRE3", "MRVE3", "BEEF3", "AZUL4", "COGN3", "MGLU3",
            "OIBR3", "IRBR3", "GOAU4", "USIM5", "GOLL4", "BRFS3", "YDUQ3", "HYPE3",
            "DXCO3", "BBSE3", "VBBR3", "LWSA3", "SMTO3", "SLCE3", "BRAP4", "CPFE3",
            "ALOS3", "CSAN3", "TIMS3", "PETZ3", "RECV3", "AURE3", "BRKM5", "MOVI3",
            "ALPA4", "IGTI11", "RAIZ4", "ASAI3", "MBRF3",
            # Futuros BM&F
            "WINJ26", "WINM26", "DOLJ26", "DOLK26", "WDOJ26", "WDOK26", "WDOM26",
            # Índices
            "IBOV", "IFIX", "SMLL", "IDIV",
            # ETFs
            "BOVA11", "SMAL11", "IVVB11", "HASH11",
        ]
    },
    {
        "nome": "Forex/Moedas",
        "hosts": [os.getenv("CEDRO_FX_HOST", "datafeed1.cedrotech.com"), os.getenv("CEDRO_FX_FAILOVER", "datafeed2.cedrotech.com")],
        "port": 81,
        "user": os.getenv("CEDRO_FX_USER"),
        "pass": os.getenv("CEDRO_FX_PASS"),
        "ativos": [
            # Forex
            "AUDCAD", "AUDCHF", "AUDJPY", "AUDNZD", "AUDUSD", "CADJPY", "CADUSD",
            "CHFJPY", "CHFUSD", "EURAUD", "EURCAD", "EURCHF", "EURGBP", "EURJPY",
            "EURNZD", "EURUSD", "GBPAUD", "GBPCAD", "GBPCHF", "GBPJPY", "GBPNZD",
            "GBPUSD", "JPYUSD", "NZDJPY", "NZDUSD", "USDCAD", "USDCHF", "USDJPY",
            # Moedas
            "DOLCM", "EURCM", "GBPCM", "USD", "GBP", "JPY", "CHF", "AUD", "CAD",
            "NZD", "CNY", "MXN", "ARS", "ZAR",
            # Crypto
            "BITCOIN", "ETHEREUM",
        ]
    },
]

# Set com todos os ativos para lookup rápido
ALL_ATIVOS = set()
for srv in SERVIDORES:
    ALL_ATIVOS.update(srv["ativos"])

# ================= ESTADO EM MEMÓRIA =================
candles_atuais = {}
lock_candles = threading.Lock()

def init_candle(symbol, minute_str):
    return {
        "symbol": symbol,
        "ts": minute_str,
        "open_price": None,
        "high": None,
        "low": None,
        "close_price": None,
        "previous_close": None,
        "trades_count": 0,
        "volume_quantity": 0,
        "volume_financial": 0.0,
        "_last_accum_trades": None,
        "_last_accum_vol_qty": None,
        "_last_accum_vol_fin": None
    }

# ================= THREAD: PERSISTÊNCIA (BIGQUERY) =================
def bq_writer_thread():
    print("[THREAD BQ] Iniciada. Aguardando virada de minuto...")
    ultimo_minuto_salvo = ""
    candles_ja_salvos = set()  # Rastreia symbol+ts já enviados ao BQ

    while True:
        time.sleep(1)
        agora = datetime.now()

        # Só processa na virada de minuto (segundo 0-2) e se ainda não salvou esse minuto
        if agora.second > 2:
            continue

        minuto_atual = agora.replace(second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M:00")
        if minuto_atual == ultimo_minuto_salvo:
            continue
        ultimo_minuto_salvo = minuto_atual

        # O minuto anterior é o que acabou de fechar
        minuto_fechado = (agora.replace(second=0, microsecond=0) - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:00")

        linhas_para_salvar = []

        with lock_candles:
            for symbol, candle in list(candles_atuais.items()):
                if candle["open_price"] is not None:
                    registro = {
                        "symbol": candle["symbol"],
                        "ts": candle["ts"],
                        "open_price": candle["open_price"],
                        "high": candle["high"],
                        "low": candle["low"],
                        "close_price": candle["close_price"],
                        "previous_close": candle["previous_close"],
                        "trades_count": candle["trades_count"],
                        "volume_quantity": candle["volume_quantity"],
                        "volume_financial": candle["volume_financial"],
                        "is_after_market": 0
                    }
                    linhas_para_salvar.append(registro)

                novo_candle = init_candle(symbol, minuto_atual)
                novo_candle["_last_accum_trades"] = candle["_last_accum_trades"]
                novo_candle["_last_accum_vol_qty"] = candle["_last_accum_vol_qty"]
                novo_candle["_last_accum_vol_fin"] = candle["_last_accum_vol_fin"]
                novo_candle["previous_close"] = candle["previous_close"]
                candles_atuais[symbol] = novo_candle

        if linhas_para_salvar:
            # Deduplicar por symbol+ts e filtrar já salvos
            dedup = {}
            for reg in linhas_para_salvar:
                key = f"{reg['symbol']}_{reg['ts']}"
                if key in candles_ja_salvos:
                    continue
                if key not in dedup or reg["trades_count"] > dedup[key]["trades_count"]:
                    dedup[key] = reg
            linhas_dedup = list(dedup.values())
            removidos = len(linhas_para_salvar) - len(linhas_dedup)
            if linhas_dedup:
                print(f"\n[BQ] Salvando {len(linhas_dedup)} candles do minuto {minuto_fechado}" + (f" ({removidos} ja salvos/duplicados)" if removidos else "") + "...")
                try:
                    # Instancia o cliente localmente para evitar conexões TCP ociosas (SSL EOF)
                    bq_client = bigquery.Client()
                    errors = bq_client.insert_rows_json(TABLE_ID, linhas_dedup)
                    if errors:
                        print(f"[ERRO BQ] Falha na insercao: {errors}")
                    else:
                        print(f"[BQ] {len(linhas_dedup)} candles salvos com sucesso!")
                        for key in dedup:
                            candles_ja_salvos.add(key)
                except Exception as e:
                    print(f"[ERRO BQ] Exception ao tentar salvar: {e}")
                
                # Limpa chaves antigas (mais de 5 min) para não crescer infinito
                minuto_limite = (datetime.now() - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:00")
                candles_ja_salvos = {k for k in candles_ja_salvos if k.split('_')[1] >= minuto_limite}

# ================= PROCESSAMENTO DE MENSAGEM SQT =================
def process_sqt_message(msg, ativos_permitidos):
    partes = msg.replace("!", "").strip().split(":")
    if len(partes) < 3:
        return

    symbol = partes[1]
    if symbol not in ativos_permitidos:
        return

    agora_minuto = datetime.now().replace(second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M:00")

    with lock_candles:
        if symbol not in candles_atuais:
            candles_atuais[symbol] = init_candle(symbol, agora_minuto)

        candle = candles_atuais[symbol]

        i = 3
        while i < len(partes) - 1:
            idx = partes[i]
            try:
                val = float(partes[i+1])
            except ValueError:
                i += 2
                continue

            if idx == "2":
                if candle["open_price"] is None:
                    candle["open_price"] = val
                    candle["high"] = val
                    candle["low"] = val
                else:
                    candle["high"] = max(candle["high"], val)
                    candle["low"] = min(candle["low"], val)
                candle["close_price"] = val

            elif idx == "13":
                candle["previous_close"] = val

            elif idx == "8":
                accum = int(val)
                if candle["_last_accum_trades"] is not None:
                    diff = accum - candle["_last_accum_trades"]
                    if diff > 0:
                        candle["trades_count"] += diff
                candle["_last_accum_trades"] = accum

            elif idx == "9":
                accum = int(val)
                if candle["_last_accum_vol_qty"] is not None:
                    diff = accum - candle["_last_accum_vol_qty"]
                    if diff > 0:
                        candle["volume_quantity"] += diff
                candle["_last_accum_vol_qty"] = accum

            elif idx == "10":
                accum = float(val)
                if candle["_last_accum_vol_fin"] is not None:
                    diff = accum - candle["_last_accum_vol_fin"]
                    if diff > 0:
                        candle["volume_financial"] += diff
                candle["_last_accum_vol_fin"] = accum

            i += 2

# ================= CONEXÃO COM FAILOVER =================
def connect_with_failover(hosts, port, user, passwd, nome):
    """Tenta conectar no host primário, se falhar tenta o secundário."""
    for i, host in enumerate(hosts):
        try:
            label = "primário" if i == 0 else "failover"
            print(f"[{nome}] Conectando em {host}:{port} ({label})...")
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(60.0)
            sock.connect((host, port))
            sock.sendall(b"\r\n")

            def read_until(keyword):
                buffer = ""
                while keyword not in buffer:
                    chunk = sock.recv(1024).decode('utf-8', errors='ignore')
                    if not chunk:
                        raise ConnectionError("Conexão fechada.")
                    buffer += chunk
                return buffer

            read_until("Username:")
            sock.sendall(f"{user}\r\n".encode('utf-8'))
            read_until("Password:")
            sock.sendall(f"{passwd}\r\n".encode('utf-8'))
            read_until("You are connected")
            print(f"[{nome}] Login OK em {host} ({label})")
            return sock, host

        except Exception as e:
            print(f"[{nome}] Falha em {host}: {e}")
            try:
                sock.close()
            except:
                pass
            if i < len(hosts) - 1:
                print(f"[{nome}] Tentando failover...")
                time.sleep(2)
            else:
                raise ConnectionError(f"[{nome}] Todos os servidores falharam")

# ================= THREAD: LISTENER SOCKET (1 por servidor) =================
def socket_listener_thread(servidor_config):
    nome = servidor_config["nome"]
    hosts = servidor_config["hosts"]
    port = servidor_config["port"]
    user = servidor_config["user"]
    passwd = servidor_config["pass"]
    ativos = servidor_config["ativos"]
    ativos_set = set(ativos)

    while True:
        try:
            sock, host_conectado = connect_with_failover(hosts, port, user, passwd, nome)

            # Envia as assinaturas em lote rápido para não encher o buffer TCP de leitura
            # e evitar que a Cedro feche a conexão (Broken Pipe)
            bloco_assinaturas = "".join([f"SQT {ativo}\r\n" for ativo in ativos])
            sock.sendall(bloco_assinaturas.encode('utf-8'))
            
            print(f"[{nome}] {len(ativos)} ativos assinados em {host_conectado}. Escutando...")

            buffer = ""
            while True:
                dados = sock.recv(16384).decode('utf-8', errors='ignore')
                if not dados:
                    raise ConnectionError("Servidor encerrou a conexão de streaming.")

                buffer += dados

                while "!" in buffer:
                    mensagem, buffer = buffer.split("!", 1)
                    mensagem = mensagem.strip()

                    if mensagem.startswith("T:"):
                        process_sqt_message(mensagem, ativos_set)
                    elif mensagem.startswith("E:"):
                        print(f"[{nome} ERRO] {mensagem}")

        except Exception as e:
            print(f"[{nome} ERRO REDE] Conexão caiu: {e}")
            print(f"[{nome}] Reconectando em 5 segundos (com failover)...")
            try:
                sock.close()
            except:
                pass
            time.sleep(5)

# ================= HEALTH CHECK SERVER =================
from http.server import BaseHTTPRequestHandler, HTTPServer

class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain")
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        # Silencia logs de health check para não sujar o stdout
        return

def run_health_check_server():
    port = int(os.getenv("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
    print(f"[HEALTH] Servidor de health check rodando na porta {port}")
    server.serve_forever()

# ================= SCRIPT PRINCIPAL =================
def main():
    total_ativos = sum(len(s["ativos"]) for s in SERVIDORES)
    print(f"Assets Extractor V2 — {total_ativos} ativos | Tabela: {TABLE_ID}")
    print(f"Servidores: {len(SERVIDORES)} (com failover)")
    for srv in SERVIDORES:
        print(f"  {srv['nome']}: {srv['hosts'][0]} → failover {srv['hosts'][1]}")

    # 1. Inicia servidor de Health Check (Requisito Cloud Run Service)
    health_thread = threading.Thread(target=run_health_check_server, daemon=True)
    health_thread.start()

    # 2. Inicia thread BQ writer
    writer = threading.Thread(target=bq_writer_thread, daemon=True)
    writer.start()

    # 3. Inicia 1 thread listener por servidor
    for servidor in SERVIDORES:
        t = threading.Thread(target=socket_listener_thread, args=(servidor,), daemon=True)
        t.start()
        print(f"[MAIN] Thread iniciada: {servidor['nome']} ({len(servidor['ativos'])} ativos)")
        time.sleep(1)

    print(f"\n[MAIN] Todas as threads iniciadas. Escutando...")
    print(f"[MAIN] Pressione Ctrl+C para parar.\n")

    # 4. Main thread mostra status a cada 60s
    try:
        while True:
            time.sleep(60)
            with lock_candles:
                ativos_com_dados = sum(1 for c in candles_atuais.values() if c["open_price"] is not None)
                total_registrados = len(candles_atuais)
            print(f"[STATUS] {ativos_com_dados}/{total_registrados} ativos com ticks no minuto atual")
    except KeyboardInterrupt:
        print("\n[MAIN] Encerrando...")

if __name__ == "__main__":
    main()
