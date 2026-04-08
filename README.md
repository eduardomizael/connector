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

ou via git:

```bash
uv add git+https://github.com/eduardomizael/connector.git
```

**Usando `pip` em outro local:**

```bash
pip install -e "/caminho/absoluto/para/connector"
```

ou via git:

```bash
pip install -e git+https://github.com/eduardomizael/connector.git
```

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

* `get_status()`: Retorna status das bombas.
* `get_refuelling_paf1()`: Retorna informação do abastacimento no ponteiro atual da automação.
* `advance_sale_pointer()`: Avança o ponteiro de leitura de vendas da automação.

### Gestão de Preços (Unit_Prices)

* `get_unit_price()`: Lê o preço de um bico.
* `set_unit_price()`: Grava o preço de um bico.
* `get_unit_prices()`: Lê os preços dos bicos selecionados.
* `set_unit_prices()`: Grava os preços nos bicos selecionados.

### Controle de Frentistas e Cartões (Identificadores)

* `get_identifier()`: Lê um identificador da memória da automação.
* `set_identifier()`: Grava um identificador na memória da automação.
* `get_identifiers()`: Lê todos os identificadores gravados na memória da automação.
* `delete_identifier()`: Apaga um identificador da memória da automação.
* `clear_identifiers()`: Apaga todos os identificadores da memória da automação.

#### **Blacklist:** Comandos de lista negra

* `blacklist_identifier`: Adiciona um identificador à lista negra.
* `unblacklist_identifier`: Remove um identificador da lista negra.
* `clear_blacklist`: Limpa a lista negra.

### Infraestrutura

* `get_clock()`: Lê o relógio da automação.
* `set_clock()`: Grava o relógio da automação.

---

## Próximos passos

* Implementar conector para comunicação serial.
* Implementar o restante dos comandos de comunicação com a automação de acordo com manual/documentação oficial.
* Solução de bugs menores e tratamentos de exceções.
* extender testes unitários.
