import sys
from pathlib import Path

# Adiciona a raiz do projeto ao caminho de busca do Python.
# Sem isso, o pytest não consegue encontrar a pasta src
# quando é executado de qualquer lugar do sistema.
sys.path.insert(0, str(Path(__file__).parent))