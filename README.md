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

Como o pacote usa o padrão recomendado de biblioteca, você tem suporte total a importações simplificadas. Dentro de qualquer script que queira integrá-lo, o uso é imediato:

```python
from connector import AutomationClient
from connector.types import NozzleLocation

# O AutomationClient já pode ser usado em sua infra-estrutura
```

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

3. **Gerar Versões de Lançamento Distribuidas (`.whl` e `.tar.gz`)**:
   ```bash
   uv build
   ```
   > Os arquivos serão jogados na pasta `dist/`.
