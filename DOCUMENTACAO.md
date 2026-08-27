# JOVI SmartLens — Central de Leituras

### Especificação técnica do projeto

**Disciplina:** Computational Thinking with Python
**Entrega:** Challenge FIAP 2026 — Sprint 4
**Parceria:** JOVI Smartphone

**Integrantes**

| Nome completo | RM | Responsabilidade |
| --- | --- | --- |
| João Matheus Feliciano de Bueno | 569850 | Storytelling e conteúdo |
| Pedro Viana | 572971 | Front-end e interface |
| Lucas Kobayashi | 569905 | Python e lógica da solução |
| Jhonathan Dourado | 569568 | Full stack |

---

## Sumário

1. [Descritivo do projeto](#1-descritivo-do-projeto)
   - 1.1 [Objetivos](#11-objetivos)
   - 1.2 [Justificativa](#12-justificativa)
   - 1.3 [Funcionalidades implementadas](#13-funcionalidades-implementadas)
2. [Como executar](#2-como-executar)
3. [Organização do código](#3-organização-do-código)
   - 3.1 [Estruturas de dados](#31-estruturas-de-dados)
   - 3.2 [Subrotinas](#32-subrotinas)
   - 3.3 [Regras de detecção de contexto](#33-regras-de-detecção-de-contexto)
   - 3.4 [Validações de entrada](#34-validações-de-entrada)
4. [Justificativa de alterações em relação à Sprint anterior](#4-justificativa-de-alterações-em-relação-à-sprint-anterior)
   - 4.1 [O que foi adicionado](#41-o-que-foi-adicionado)
   - 4.2 [O que foi modificado](#42-o-que-foi-modificado)
   - 4.3 [O que foi removido](#43-o-que-foi-removido)
5. [Roteiro de teste](#5-roteiro-de-teste)

---

## 1. Descritivo do projeto

### 1.1 Objetivos

O JOVI SmartLens é a camada de software proposta pela equipe para o JOVI X300 Ultra: em vez de o
usuário procurar o modo de câmera dentro de menus, o aparelho lê o contexto da cena pelos sensores e
sugere o modo adequado num card discreto, ativável com um toque.

Este programa em Python é a **implementação em console da lógica central dessa solução**. Ele permite:

- alimentar o sistema com as leituras dos sensores (distância, luminosidade, movimento, rosto e texto);
- executar o algoritmo de detecção de contexto e obter o modo sugerido com o respectivo grau de confiança;
- registrar as capturas aceitas e consultá-las depois;
- acompanhar estatísticas de uso da solução;
- configurar quais modos podem ser sugeridos.

O objetivo é validar a regra de negócio do SmartLens de forma independente da interface gráfica,
antes de ela ser levada para o aplicativo da câmera.

### 1.2 Justificativa

O problema levantado no Challenge é que boa parte do potencial do X300 Ultra (lentes ZEISS, sensor de
200 MP) se perde porque o caminho até o modo certo é longo demais para o tempo que a cena dura. Medimos
esse caminho: **seis toques** em um aparelho comum contra **dois** com o SmartLens.

Para que essa promessa se sustente, três decisões precisam ser verificáveis antes de qualquer tela:

1. **O modo escolhido é o certo para aquela cena?** É o que a função de detecção resolve.
2. **A sugestão é confiável o suficiente para aparecer?** Sugerir errado é pior que não sugerir, por
   isso existe um limiar mínimo de confiança de 80%.
3. **O usuário continua no controle?** A sugestão pode ser recusada e qualquer modo pode ser desligado.

Um programa de console é o formato mais direto para testar essas três decisões, porque expõe as
entradas dos sensores e a saída do algoritmo sem nada no meio.

### 1.3 Funcionalidades implementadas

O menu principal oferece sete opções, e o programa retorna a ele após cada operação.

| Opção | Funcionalidade | O que faz |
| --- | --- | --- |
| 1 | Registrar uma leitura de cena | Recebe as cinco leituras dos sensores, executa a detecção, exibe o modo sugerido com confiança e parâmetros (ISO, abertura e obturador) e registra a captura caso o usuário aceite |
| 2 | Listar capturas registradas | Mostra todas as capturas em tabela, com ID, modo, confiança, ISO, abertura e data |
| 3 | Buscar capturas por modo | Filtra as capturas de um modo específico e informa quantas são, do total |
| 4 | Estatísticas de uso | Total de leituras, confiança média, modo mais sugerido, melhor leitura, segundos poupados e um gráfico de barras da distribuição por modo |
| 5 | Preferências de sugestão | Liga e desliga cada modo; os desligados deixam de ser sugeridos |
| 6 | Remover uma captura | Remove uma captura pelo ID, com confirmação antes |
| 7 | Sair | Encerra a execução exibindo o total da sessão |

Três comportamentos merecem destaque, por representarem regras do produto:

- **Nenhum contexto reconhecido:** se a cena não bate com nenhuma regra, o programa informa que o
  aparelho segue no modo automático em vez de forçar uma sugestão.
- **Confiança abaixo do limiar:** se o melhor candidato fica abaixo de 80%, a sugestão é suprimida.
- **Modo desligado nas preferências:** mesmo que a detecção acerte, um modo desativado não é sugerido.

---

## 2. Como executar

Requisito: **Python 3.8 ou superior**. Não há bibliotecas externas — apenas a `datetime`, da biblioteca
padrão.

```bash
python smartlens.py
```

Em ambientes onde o comando `python` aponta para a versão 2, use `python3 smartlens.py`.

A navegação é feita digitando o número da opção e pressionando ENTER. Entradas inválidas são recusadas
com mensagem explicativa e o campo é pedido de novo, sem derrubar o programa.

---

## 3. Organização do código

### 3.1 Estruturas de dados

| Estrutura | Tipo | Papel |
| --- | --- | --- |
| `MODOS` | dicionário de dicionários | Catálogo dos seis modos. Cada chave (`macro`, `noturno`, `retrato`, `documento`, `paisagem`, `esportivo`) guarda nome, descrição da cena, dica de uso e as faixas de ISO e abertura |
| `capturas` | lista de dicionários | Registro das capturas aceitas na sessão. Cada item guarda ID, modo, confiança, leituras dos sensores, parâmetros calculados e data |
| `preferencias` | dicionário | Estado de ligado/desligado de cada modo |
| `candidatos` | lista de tuplas | Usada dentro da detecção: junta os modos possíveis com suas confianças e é ordenada para escolher o melhor |
| `acoes` | dicionário | Associa cada número do menu à função correspondente, evitando uma cadeia longa de `if`/`elif` |

### 3.2 Subrotinas

O programa é dividido em funções de responsabilidade única, agrupadas em quatro camadas:

**Apresentação** — `linha`, `titulo`, `subtitulo`, `aviso`, `sucesso`, `pausar`,
`imprimir_cabecalho_tabela`, `imprimir_linha_captura`, `mostrar_menu`.

**Entrada validada** — `ler_texto`, `ler_inteiro`, `ler_decimal`, `ler_sim_nao`.

**Regra de negócio** — `detectar_contexto`, `montar_parametros`, `limitar`, `modos_disponiveis`,
`contar_por_modo`, `media_confianca`, `tempo_economizado`.

**Funcionalidades do menu** — `registrar_leitura`, `listar_capturas`, `buscar_por_modo`,
`mostrar_estatisticas`, `configurar_preferencias`, `remover_captura`.

O uso de parâmetros e retornos segue a mesma regra em todas elas: as funções de regra de negócio são
**puras** (recebem valores, devolvem resultado e não imprimem nada), o que permite testá-las
isoladamente; as funções de menu recebem as coleções (`capturas`, `preferencias`) como parâmetro e as
modificam, em vez de depender de variáveis globais.

### 3.3 Regras de detecção de contexto

A função `detectar_contexto` monta uma lista de candidatos e devolve o de maior confiança. Cada regra
corresponde a um requisito funcional do escopo do projeto (RF02).

| Condição da cena | Modo sugerido | Confiança |
| --- | --- | --- |
| Distância ≤ 10 cm | Super Macro | 82% a 99%, quanto mais perto, maior |
| Texto e bordas retas no quadro | Documento | 88% |
| Rosto identificado | Retrato ZEISS | 86% |
| Velocidade ≥ 12 km/h | Esportivo | 80% a 96%, conforme a velocidade |
| Luminosidade ≤ 30 lux | Noturno Pro | 81% a 98%, quanto mais escuro, maior |
| Distância ≥ 300 cm e luminosidade > 200 lux | Paisagem HDR | 84% |

Quando mais de uma condição é satisfeita, vence a de maior confiança — é o que faz uma cena escura a
5 cm de distância ser classificada como Noturno Pro (93,5%) em vez de Super Macro (90,5%).

### 3.4 Validações de entrada

Nenhuma entrada do usuário é aceita sem verificação. Todas as validações ficam concentradas nas quatro
funções de leitura, que só retornam quando o valor é válido:

| Função | Rejeita |
| --- | --- |
| `ler_inteiro` | Texto vazio, caracteres não numéricos e valores fora da faixa permitida |
| `ler_decimal` | Texto vazio, valores não numéricos e valores fora da faixa; aceita vírgula ou ponto como separador decimal |
| `ler_texto` | Texto vazio quando o campo é obrigatório |
| `ler_sim_nao` | Qualquer resposta diferente de S/SIM ou N/NÃO |

---

## 4. Justificativa de alterações em relação à Sprint anterior

A Sprint 4 manteve todo o escopo de uso do JOVI SmartLens criado na Sprint 3 (menu iterativo, sensores simulados, cálculos matemáticos), mas trouxe robustez para armazenamento e integração.

### 4.1 O que foi adicionado

- **Persistência de Dados (JSON):** Agora o sistema salva as `capturas` e `preferencias` em `dados.json`. Quando o programa fecha, ele não perde mais o histórico. Ao iniciar, ele automaticamente carrega as configurações da última sessão.
- **Integração com API Externa:** Implementamos a função `consultar_contexto_api()`, que faz uma requisição HTTP via `urllib.request` para a API pública `http://ip-api.com/json`. Ao registrar uma leitura, o sistema busca os dados de geolocalização do usuário para enriquecer o metadado da foto (ex: em qual cidade/estado ela foi tirada).
- **Tratamento de Exceções (`try/except`):** Diversos blocos de segurança foram adicionados:
  - No `ler_decimal` e `ler_inteiro` para tratar conversões inválidas (`ValueError`).
  - Nas rotinas de arquivo para suportar `FileNotFoundError` (se o json não existir) ou `JSONDecodeError`.
  - Nas rotinas de rede para capturar perfeitamente `URLError` e `TimeoutError`, fazendo o programa voltar graciosamente para o modo "offline" se estiver sem internet.

### 4.2 O que foi modificado

- **Carregamento e Salvamento Centralizado:** As opções de menu (como registrar captura, mudar preferência, deletar) agora gravam as mudanças no `dados.json` automaticamente sempre que alteram o estado do sistema.

### 4.3 O que foi removido

| Estado | 4 listas globais | 1 lista e 1 dicionário passados por parâmetro |
| Funcionalidades | 4 | 6 |
| Versão mínima do Python | 3.10 (`match/case`) | 3.8 |
| Console Windows padrão | Encerra com `UnicodeEncodeError` | Executa sem configuração |

## 5. Roteiro de teste

Sequência sugerida para demonstrar o programa em funcionamento:

| Passo | Entradas | Resultado esperado |
| --- | --- | --- |
| 1 | Opção 1 → `2.4` / `500` / `0` / `n` / `n` → `s` | Super Macro com 94,9% de confiança, captura registrada |
| 2 | Opção 1 → `5` / `8` / `0` / `n` / `n` → `s` | Noturno Pro com 93,5% — vence o Macro por confiança |
| 3 | Opção 1 → `900` / `15` / `45` / `n` / `n` → `s` | Esportivo com 96% |
| 4 | Opção 1 → `50` / `500` / `0` / `n` / `n` | Nenhum contexto reconhecido, sem sugestão |
| 5 | Opção 5 → `2` | Noturno Pro desligado |
| 6 | Opção 1 → `5` / `8` / `0` / `n` / `n` | Sugestão suprimida por preferência |
| 7 | Opção 4 | Estatísticas com confiança média e distribuição |
| 8 | Opção 6 → ID válido → `s` | Captura removida |
| 9 | Menu → `abc`, `99`, `0` | Três recusas com mensagem explicativa |
| 10 | Opção 7 | Encerramento com total da sessão |

---

## Onde e como a IA foi utilizada

A IA (Claude, da Anthropic) foi usada como apoio à escrita do código: a partir do escopo e do backlog
definidos pela equipe nas sprints anteriores, ajudou a organizar o programa em subrotinas, a desenhar
as funções de validação de entrada e a estruturar este documento. As regras de detecção de contexto,
os limiares e as faixas de parâmetros vieram do documento de escopo do projeto, escrito pela equipe.
Todo o código foi executado e testado por nós — o roteiro da seção 5 corresponde aos testes que
realizamos — e ajustado antes da entrega.
