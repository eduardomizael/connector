# Connector

Pacote Python independente desenvolvido para integrar, através de comandos de rede e protocolos de comunicação, automações remotas a sistemas base.

## 🚀 Como Usar

### Instalação

Você pode instalar e gerenciar o `connector` de diversas formas usando ferramentas modernas ou ferramentas nativamente distribuídas pelo Python.

**Usando `uv` (Recomendado):**
Em um projeto externo, rodando na mesma máquina em que este pacote esteja, execute:

```bash
uv add "/caminho/absoluto/para/connector"
```

**Usando `pip` em outro local:**

```bash
pip install -e "/caminho/absoluto/para/connector"
```

> **Nota:** Quando o pacote for publicado no ambiente remoto público do PyPI, você usara `uv add connector` ou `pip install connector` normalmente.

### Exemplo Básico

Como o pacote usa o padrão recomendado de biblioteca, você tem suporte total a importações simplificadas. O pacote disponibiliza o facilitador `build_tcp_client` para você não precisar se preocupar com a infraestrutura de transporte de rede (TCP).

Dentro de qualquer script que queira integrá-lo, o uso é imediato:

```python
from connector import build_tcp_client, AutomationClient

# Conecta na automação utilizando TCP
client = build_tcp_client(host="192.168.0.10", port=1771)

# Lê o status atual do equipamento através do AutomationClient
resultado = client.get_status()
if resultado.success:
    print("Sucesso ao ler status!")
```

---

## ⚙️ Métodos Disponíveis no `AutomationClient`

Ao criar a instância do cliente com `build_tcp_client`, você terá em mãos mapeamentos precisos que convertem a complexidade do protocolo binário/decimal da automação em funções simples do dia a dia:

### Abastecimentos e Monitoração

* `get_status()`: Solicita confirmação de comunicação e status vivo do equipamento.
* `get_refuelling_paf1()`: Resgata blocos completos de informações (volumes, preço, totais) para o abastecimento em memória pendente mais antigo (perfeito para PAF-ECF e conciliação BR).
* `advance_sale_pointer()`: Manda o dispositivo físico liberar a memória e prosseguir a fila após você salvar no seu banco de dados local.

### Gestão de Preços (Unit_Prices)

* `get_unit_price()` / `set_unit_price()`: Operações isoladas que resgatam ou atualizam o valor programado dentro de um determinado `nozzle` (bico). Conta também com versão estendida `_extended` para terminais compatíveis com Débito/PIX.
* `get_unit_prices()` / `set_unit_prices()`: Coleta e aplica preços de forma controlada em **lote**, enviando vários de uma vez com sleeps projetados contra saturação do IP.
* `get_all_unit_prices()`: Mapeia de surpresa a planta toda do posto, lendo passivamente até 12 canais totais num loop único.

### Controle de Frentistas e Cartões (Identificadores)

* `get_identifier()` / `set_identifier()`: Lê ou escreve fisicamente permissões de iButton e tags na memória base.
* `get_identifiers()`: Extração em massa paginada do pool de registros inteiros.
* `delete_identifier()` / `clear_identifiers()`: Revoga percursores de identificação, desativando acesso na ilha.
* **Blacklist:** Familia inteira de métodos (`blacklist_identifier`, `unblacklist_identifier`, `clear_blacklist`) projetada para barrar acesso momentâneo a determinadas tags que não podem ser autorizadas por restrição comercial do host.

### Infraestrutura

* `get_clock()` / `set_clock()`: Interage com o RTC (Real-Time Clock) soldado na placa mãe da automação sincronizando tempo entre as transações do posto.

---

## 🛠 Desenvolvimento e Testes Locais

Para contribuir com o projeto e utilizar sua infra-estrutura de testes embarcada, sugerimos que utilize o [`uv`](https://github.com/astral-sh/uv).

Na raiz **deste repositório**:

1. **Rodar os Testes** (Instala o ambiente local e roda os scripts unificados do Pytest nas pastas raiz):

   ```bash
   uv run pytest tests/
   ```

2. **Abrir uma Sessão Interativa do Python isolada com os arquivos do pacote prontos**:

   ```bash
   uv run python
   >>> from connector import AutomationClient
   ```
