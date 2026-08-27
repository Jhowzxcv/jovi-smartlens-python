import json
import os
import urllib.error
import urllib.request
from datetime import datetime

LARGURA = 76
DIRETORIO_ATUAL = os.path.dirname(os.path.abspath(__file__))
ARQUIVO_DADOS = os.path.join(DIRETORIO_ATUAL, "dados.json")

MODOS = {
    "macro": {
        "nome": "Super Macro",
        "cena": "Objeto a poucos centimetros da lente",
        "dica": "Foco travado a 2 cm, com estabilizacao para tremor de mao.",
        "iso": (50, 400),
        "abertura": (1.8, 2.8),
    },
    "noturno": {
        "nome": "Noturno Pro",
        "cena": "Luz baixa e sem tripe",
        "dica": "Exposicao longa com fusao de quadros; segure firme por 2 segundos.",
        "iso": (1600, 6400),
        "abertura": (1.6, 1.9),
    },
    "retrato": {
        "nome": "Retrato ZEISS",
        "cena": "Rosto identificado no quadro",
        "dica": "Desfoque de fundo com o desenho das lentes ZEISS Biotar.",
        "iso": (100, 800),
        "abertura": (1.6, 2.2),
    },
    "documento": {
        "nome": "Documento",
        "cena": "Texto e bordas retas no quadro",
        "dica": "Recorte automatico, perspectiva corrigida e contraste de leitura.",
        "iso": (100, 640),
        "abertura": (2.0, 2.8),
    },
    "paisagem": {
        "nome": "Paisagem HDR",
        "cena": "Horizonte amplo e ceu claro",
        "dica": "HDR em 200 MP, sem estourar o ceu nem fechar as sombras.",
        "iso": (50, 200),
        "abertura": (2.2, 4.0),
    },
    "esportivo": {
        "nome": "Esportivo",
        "cena": "Movimento rapido atravessando o quadro",
        "dica": "Obturador curto para congelar o assunto, com foco continuo.",
        "iso": (200, 1600),
        "abertura": (1.8, 2.4),
    },
}

LIMIAR_CONFIANCA = 80.0
SEGUNDOS_POR_LEITURA = 4.2


def linha(caractere="-"):
    print(caractere * LARGURA)


def titulo(texto):
    print()
    linha("=")
    print(texto.center(LARGURA))
    linha("=")


def subtitulo(texto):
    print()
    print(texto)
    linha()


def aviso(texto):
    print("  [!] " + texto)


def sucesso(texto):
    print("  [ok] " + texto)


def pausar():
    input("\n  Pressione ENTER para voltar ao menu principal... ")


def ler_texto(rotulo, obrigatorio=True):
    while True:
        valor = input(rotulo).strip()
        if valor or not obrigatorio:
            return valor
        aviso("Este campo nao pode ficar vazio.")


def ler_decimal(rotulo, minimo, maximo):
    while True:
        bruto = input(rotulo).strip().replace(",", ".")
        if not bruto:
            aviso("Digite um numero.")
            continue
        try:
            valor = float(bruto)
        except ValueError:
            aviso("Valor invalido. Use apenas numeros, por exemplo 2.4")
            continue
        if valor < minimo or valor > maximo:
            aviso("Informe um valor entre {} e {}.".format(minimo, maximo))
            continue
        return valor


def ler_inteiro(rotulo, minimo, maximo):
    while True:
        bruto = input(rotulo).strip()
        if not bruto:
            aviso("Digite um numero.")
            continue
        if not (bruto.isdigit() or (bruto.startswith("-") and bruto[1:].isdigit())):
            aviso("Valor invalido. Digite apenas numeros inteiros.")
            continue
        valor = int(bruto)
        if valor < minimo or valor > maximo:
            aviso("Escolha um numero entre {} e {}.".format(minimo, maximo))
            continue
        return valor


def ler_sim_nao(rotulo):
    while True:
        valor = input(rotulo).strip().lower()
        if valor in ("s", "sim"):
            return True
        if valor in ("n", "nao", "não"):
            return False
        aviso("Responda com S para sim ou N para nao.")


def limitar(valor, minimo, maximo):
    return max(minimo, min(maximo, valor))


# ==============================================================================
# PERSISTENCIA DE DADOS (JSON) COM TRATAMENTO DE EXCECOES
# ==============================================================================

def carregar_dados():
    """Carrega capturas e preferencias do arquivo dados.json com tratamento de excecoes."""
    capturas_padrao = []
    preferencias_padrao = {modo_id: True for modo_id in MODOS}

    if not os.path.exists(ARQUIVO_DADOS):
        salvar_dados(capturas_padrao, preferencias_padrao)
        return capturas_padrao, preferencias_padrao

    try:
        with open(ARQUIVO_DADOS, "r", encoding="utf-8") as f:
            conteudo = json.load(f)
            capturas = conteudo.get("capturas", [])
            preferencias_carregadas = conteudo.get("preferencias", {})
            # Garante que todos os modos do sistema existam nas preferencias
            preferencias = {
                modo_id: preferencias_carregadas.get(modo_id, True) for modo_id in MODOS
            }
            return capturas, preferencias
    except json.JSONDecodeError as e:
        aviso("Arquivo dados.json com formato corrompido ({}). Usando base limpa.".format(e))
        return capturas_padrao, preferencias_padrao
    except (IOError, OSError, PermissionError) as e:
        aviso("Falha ao ler dados.json ({}). Usando memoria temporaria.".format(e))
        return capturas_padrao, preferencias_padrao
    except Exception as e:
        aviso("Erro inesperado ao carregar dados ({}). Usando valores padrao.".format(e))
        return capturas_padrao, preferencias_padrao


def salvar_dados(capturas, preferencias):
    """Salva capturas e preferencias no arquivo dados.json com tratamento de excecoes."""
    estrutura = {
        "capturas": capturas,
        "preferencias": preferencias,
        "ultima_atualizacao": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
    }
    try:
        with open(ARQUIVO_DADOS, "w", encoding="utf-8") as f:
            json.dump(estrutura, f, indent=4, ensure_ascii=False)
        return True
    except (IOError, OSError, PermissionError) as e:
        aviso("Falha de gravacao em dados.json: {}".format(e))
        return False
    except Exception as e:
        aviso("Erro inesperado ao salvar dados: {}".format(e))
        return False


# ==============================================================================
# CONSUMO DE API EXTERNA COM TRATAMENTO DE EXCECOES
# ==============================================================================

def consultar_contexto_api():
    """Obtem dados de contexto de rede/geolocalizacao via API publica externa."""
    url = "http://ip-api.com/json"
    headers = {"User-Agent": "JOVI-SmartLens/4.0"}

    try:
        requisicao = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(requisicao, timeout=3.5) as resposta:
            if resposta.status == 200:
                dados = json.loads(resposta.read().decode("utf-8"))
                if dados.get("status") == "success":
                    cidade = dados.get("city", "Desconhecida")
                    pais = dados.get("country", "Desconhecido")
                    regiao = dados.get("regionName", "")
                    fuso = dados.get("timezone", "UTC")
                    ip = dados.get("query", "0.0.0.0")
                    local_str = "{}, {} - {}".format(cidade, regiao, pais) if regiao else "{} - {}".format(cidade, pais)
                    return {
                        "local": local_str,
                        "fuso": fuso,
                        "ip": ip,
                    }
    except urllib.error.HTTPError as e:
        aviso("API externa de geolocalizacao retornou erro HTTP {}: {}".format(e.code, e.reason))
    except urllib.error.URLError as e:
        aviso("Falha de conexao com a API externa ({}).".format(e.reason))
    except (json.JSONDecodeError, UnicodeDecodeError):
        aviso("Resposta da API externa nao pode ser processada.")
    except TimeoutError:
        aviso("Tempo limite de conexao com a API externa esgotado.")
    except Exception as e:
        aviso("Nao foi possivel obter dados contextuais da API: {}".format(e))

    return None


# ==============================================================================
# REGRAS DE DETECCAO E CALCULO DE PARAMETROS
# ==============================================================================

def detectar_contexto(distancia_cm, luminosidade_lux, velocidade_kmh, tem_rosto, tem_texto):
    candidatos = []

    if distancia_cm <= 10:
        forca = 1 - (distancia_cm / 10)
        candidatos.append(("macro", 82 + forca * 17))

    if tem_texto:
        candidatos.append(("documento", 88.0))

    if tem_rosto:
        candidatos.append(("retrato", 86.0))

    if velocidade_kmh >= 12:
        forca = limitar((velocidade_kmh - 12) / 30, 0, 1)
        candidatos.append(("esportivo", 80 + forca * 16))

    if luminosidade_lux <= 30:
        forca = 1 - (luminosidade_lux / 30)
        candidatos.append(("noturno", 81 + forca * 17))

    if distancia_cm >= 300 and luminosidade_lux > 200:
        candidatos.append(("paisagem", 84.0))

    if not candidatos:
        return None, 0.0

    candidatos.sort(key=lambda item: item[1], reverse=True)
    modo_id, confianca = candidatos[0]
    return modo_id, round(confianca, 1)


def montar_parametros(modo_id, luminosidade_lux):
    modo = MODOS[modo_id]
    iso_minimo, iso_maximo = modo["iso"]
    abertura_minima, abertura_maxima = modo["abertura"]

    escuridao = limitar(1 - (luminosidade_lux / 400), 0, 1)
    iso = iso_minimo + (iso_maximo - iso_minimo) * escuridao
    abertura = abertura_maxima - (abertura_maxima - abertura_minima) * escuridao

    return {
        "iso": int(round(iso / 50) * 50),
        "abertura": round(abertura, 1),
        "obturador": int(limitar(round(luminosidade_lux * 2), 2, 4000)),
    }


def modos_disponiveis(preferencias):
    return [modo_id for modo_id in MODOS if preferencias.get(modo_id, True)]


# ==============================================================================
# ACOES DO SISTEMA
# ==============================================================================

def registrar_leitura(capturas, preferencias):
    titulo("REGISTRAR UMA LEITURA DE CENA")
    print("  Informe o que os sensores do aparelho estao lendo agora.\n")

    # Integracao com API externa para enriquecimento de contexto
    print("  [i] Sincronizando contexto de geolocalizacao via API...")
    contexto_api = consultar_contexto_api()
    if contexto_api:
        sucesso("Ambiente detectado: {} (Fuso: {})".format(
            contexto_api["local"], contexto_api["fuso"]))
    else:
        aviso("Modo offline: Geotagging automatico indisponivel no momento.")
    print()

    distancia = ler_decimal("  Distancia do assunto em cm (1 a 10000): ", 1, 10000)
    luminosidade = ler_decimal("  Luminosidade em lux (0 a 100000): ", 0, 100000)
    velocidade = ler_decimal("  Velocidade do assunto em km/h (0 a 200): ", 0, 200)
    tem_rosto = ler_sim_nao("  Ha um rosto no quadro? (s/n): ")
    tem_texto = ler_texto("  Ha texto ou bordas retas no quadro? (s/n): ").lower() in ("s", "sim")

    modo_id, confianca = detectar_contexto(distancia, luminosidade, velocidade, tem_rosto, tem_texto)

    subtitulo("  Resultado da leitura")

    if modo_id is None:
        aviso("Nenhum contexto reconhecido. O aparelho segue no modo automatico.")
        pausar()
        return

    if not preferencias.get(modo_id, True):
        aviso("O modo {} esta desligado nas suas preferencias.".format(MODOS[modo_id]["nome"]))
        print("       A sugestao nao sera exibida no visor.")
        pausar()
        return

    if confianca < LIMIAR_CONFIANCA:
        aviso("Confianca de {}%, abaixo do limiar de {}%.".format(confianca, LIMIAR_CONFIANCA))
        print("       O SmartLens prefere nao sugerir a arriscar um modo errado.")
        pausar()
        return

    modo = MODOS[modo_id]
    parametros = montar_parametros(modo_id, luminosidade)

    print("  Modo sugerido:  {}".format(modo["nome"]))
    print("  Cena:           {}".format(modo["cena"]))
    print("  Confianca:      {}%".format(confianca))
    print("  Parametros:     ISO {} | f/{} | 1/{}".format(
        parametros["iso"], parametros["abertura"], parametros["obturador"]))
    print("  Dica:           {}".format(modo["dica"]))
    if contexto_api:
        print("  Localizacao:    {}".format(contexto_api["local"]))
    print()

    if not ler_sim_nao("  Aceitar a sugestao e registrar a captura? (s/n): "):
        print()
        aviso("Sugestao recusada. O controle manual continua disponivel.")
        pausar()
        return

    proximo_id = max([c["id"] for c in capturas], default=0) + 1

    captura = {
        "id": proximo_id,
        "modo_id": modo_id,
        "modo": modo["nome"],
        "confianca": confianca,
        "distancia": distancia,
        "luminosidade": luminosidade,
        "iso": parametros["iso"],
        "abertura": parametros["abertura"],
        "obturador": parametros["obturador"],
        "localizacao": contexto_api["local"] if contexto_api else "Offline / Local",
        "registro": datetime.now().strftime("%d/%m/%Y %H:%M"),
    }
    capturas.append(captura)
    salvar_dados(capturas, preferencias)

    print()
    sucesso("Captura #{} registrada com {} em {} (salvo em dados.json).".format(
        captura["id"], captura["modo"], captura["registro"]))
    pausar()


def imprimir_cabecalho_tabela():
    print("  {:<4} {:<15} {:>10} {:>8} {:>7} {:>9}  {:<16}".format(
        "ID", "MODO", "CONFIANCA", "ISO", "f/", "REGISTRO", "LOCALIZACAO"))
    linha()


def imprimir_linha_captura(captura):
    local = captura.get("localizacao", "Offline / Local")
    print("  {:<4} {:<15} {:>9}% {:>8} {:>7} {:>9}  {:<16}".format(
        captura["id"],
        captura["modo"][:15],
        captura["confianca"],
        captura["iso"],
        captura["abertura"],
        captura["registro"][:10],
        local[:16],
    ))


def listar_capturas(capturas):
    titulo("CAPTURAS REGISTRADAS")

    if not capturas:
        aviso("Nenhuma captura registrada ainda.")
        print("       Use a opcao 1 para fazer a primeira leitura.")
        pausar()
        return

    imprimir_cabecalho_tabela()
    for captura in capturas:
        imprimir_linha_captura(captura)

    print()
    print("  Total: {} captura(s) persistida(s).".format(len(capturas)))
    pausar()


def buscar_por_modo(capturas):
    titulo("BUSCAR CAPTURAS POR MODO")

    if not capturas:
        aviso("Nenhuma captura registrada ainda.")
        pausar()
        return

    lista_modos = list(MODOS.keys())
    for posicao, modo_id in enumerate(lista_modos, start=1):
        print("  {} - {}".format(posicao, MODOS[modo_id]["nome"]))
    print()

    escolha = ler_inteiro("  Escolha um modo (1 a {}): ".format(len(lista_modos)), 1, len(lista_modos))
    modo_id = lista_modos[escolha - 1]

    encontradas = [captura for captura in capturas if captura["modo_id"] == modo_id]

    subtitulo("  {}".format(MODOS[modo_id]["nome"]))

    if not encontradas:
        aviso("Nenhuma captura registrada nesse modo.")
        pausar()
        return

    imprimir_cabecalho_tabela()
    for captura in encontradas:
        imprimir_linha_captura(captura)

    print()
    print("  {} de {} captura(s) usaram esse modo.".format(len(encontradas), len(capturas)))
    pausar()


def contar_por_modo(capturas):
    contagem = {}
    for captura in capturas:
        contagem[captura["modo"]] = contagem.get(captura["modo"], 0) + 1
    return contagem


def media_confianca(capturas):
    if not capturas:
        return 0.0
    soma = sum(captura["confianca"] for captura in capturas)
    return round(soma / len(capturas), 1)


def tempo_economizado(quantidade):
    return round(quantidade * SEGUNDOS_POR_LEITURA, 1)


def mostrar_estatisticas(capturas):
    titulo("ESTATISTICAS DE USO")

    if not capturas:
        aviso("Nenhuma captura registrada ainda.")
        pausar()
        return

    contagem = contar_por_modo(capturas)
    mais_usado = max(contagem, key=contagem.get)
    melhor = max(capturas, key=lambda captura: captura["confianca"])

    print("  Leituras aceitas:      {}".format(len(capturas)))
    print("  Confianca media:       {}%".format(media_confianca(capturas)))
    print("  Modo mais sugerido:    {} ({} vez(es))".format(mais_usado, contagem[mais_usado]))
    print("  Melhor leitura:        #{} com {}% ({})".format(
        melhor["id"], melhor["confianca"], melhor["modo"]))
    print("  Segundos poupados:     {} s".format(tempo_economizado(len(capturas))))

    subtitulo("  Distribuicao por modo")
    for modo, quantidade in sorted(contagem.items(), key=lambda item: item[1], reverse=True):
        barra = "#" * quantidade
        print("  {:<16} {:>3}  {}".format(modo[:16], quantidade, barra))

    pausar()


def configurar_preferencias(preferencias, capturas):
    titulo("PREFERENCIAS DE SUGESTAO")
    print("  Desligue os modos que voce nao quer ver sugeridos no visor.\n")

    lista_modos = list(MODOS.keys())
    for posicao, modo_id in enumerate(lista_modos, start=1):
        estado = "ligado " if preferencias.get(modo_id, True) else "DESLIGADO"
        print("  {} - {:<16} [{}]".format(posicao, MODOS[modo_id]["nome"], estado))

    print("  0 - Voltar sem alterar")
    print()

    escolha = ler_inteiro("  Qual modo deseja alternar? (0 a {}): ".format(len(lista_modos)), 0, len(lista_modos))

    if escolha == 0:
        return

    modo_id = lista_modos[escolha - 1]
    preferencias[modo_id] = not preferencias.get(modo_id, True)
    salvar_dados(capturas, preferencias)

    novo_estado = "ligado" if preferencias[modo_id] else "desligado"
    print()
    sucesso("{} agora esta {} (preferencia salva).".format(MODOS[modo_id]["nome"], novo_estado))

    if not modos_disponiveis(preferencias):
        print()
        aviso("Todos os modos estao desligados: o SmartLens nao vai sugerir nada.")

    pausar()


def remover_captura(capturas, preferencias):
    titulo("REMOVER UMA CAPTURA")

    if not capturas:
        aviso("Nenhuma captura registrada ainda.")
        pausar()
        return

    imprimir_cabecalho_tabela()
    for captura in capturas:
        imprimir_linha_captura(captura)
    print()

    identificadores = [captura["id"] for captura in capturas]
    print("  0 - Voltar sem remover")
    alvo = ler_inteiro("  ID da captura a remover (0 para voltar): ", 0, max(identificadores))

    if alvo == 0:
        return

    if alvo not in identificadores:
        print()
        aviso("Nao existe captura com o ID {}.".format(alvo))
        pausar()
        return

    escolhida = next(captura for captura in capturas if captura["id"] == alvo)

    print()
    if not ler_sim_nao("  Confirma remover a captura #{} ({})? (s/n): ".format(alvo, escolhida["modo"])):
        print()
        aviso("Remocao cancelada.")
        pausar()
        return

    capturas.remove(escolhida)
    salvar_dados(capturas, preferencias)
    print()
    sucesso("Captura #{} removida. Restam {} (dados.json atualizado).".format(alvo, len(capturas)))
    pausar()


def mostrar_menu(capturas, preferencias):
    titulo("JOVI SMARTLENS - CENTRAL DE LEITURAS")
    print("  Capturas salvas: {}   |   Modos ativos: {} de {}   |   Base: dados.json".format(
        len(capturas), len(modos_disponiveis(preferencias)), len(MODOS)))
    linha()
    print("  1 - Registrar uma leitura de cena")
    print("  2 - Listar capturas registradas")
    print("  3 - Buscar capturas por modo")
    print("  4 - Estatisticas de uso")
    print("  5 - Preferencias de sugestao")
    print("  6 - Remover uma captura")
    print("  7 - Sair")
    linha()


def main():
    capturas, preferencias = carregar_dados()

    acoes = {
        1: lambda: registrar_leitura(capturas, preferencias),
        2: lambda: listar_capturas(capturas),
        3: lambda: buscar_por_modo(capturas),
        4: lambda: mostrar_estatisticas(capturas),
        5: lambda: configurar_preferencias(preferencias, capturas),
        6: lambda: remover_captura(capturas, preferencias),
    }

    while True:
        mostrar_menu(capturas, preferencias)
        opcao = ler_inteiro("  Escolha uma opcao (1 a 7): ", 1, 7)

        if opcao == 7:
            salvar_dados(capturas, preferencias)
            titulo("ATE A PROXIMA")
            print("  Total de {} captura(s) salvas no arquivo dados.json.".format(len(capturas)))
            print("  Encerrando o JOVI SmartLens.\n")
            break

        acoes[opcao]()


if __name__ == "__main__":
    main()
