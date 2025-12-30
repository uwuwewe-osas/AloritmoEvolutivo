"""
Configuración centralizada del sistema de optimización de puentes.
Contiene todos los parámetros del algoritmo genético, propiedades del material,
geometría del puente y restricciones estructurales.
"""

import numpy as np

# ============================================================================
# PARÁMETROS DEL ALGORITMO GENÉTICO
# ============================================================================

# Tamaño de la población
POPULATION_SIZE = 50

# Número de generaciones
NUM_GENERATIONS = 100

# Probabilidad de cruce (crossover)
CROSSOVER_PROBABILITY = 0.8

# Probabilidad de mutación
MUTATION_PROBABILITY = 0.15

# Parámetro alpha para cruce BLX-alpha (blend crossover)
CROSSOVER_ALPHA = 0.5

# Desviación estándar para mutación gaussiana (como fracción del rango)
MUTATION_SIGMA = 0.1

# Tamaño del torneo para selección
TOURNAMENT_SIZE = 3

# Elitismo: número de mejores individuos que pasan directamente a la siguiente generación
ELITISM_COUNT = 2

# Semilla aleatoria para reproducibilidad (None para aleatoriedad completa)
RANDOM_SEED = 42

# ============================================================================
# PROPIEDADES DEL MATERIAL (Acero estructural)
# ============================================================================

# Módulo de elasticidad (Young's modulus) en Pa
YOUNGS_MODULUS = 200e9  # 200 GPa

# Densidad del material en kg/m³
DENSITY = 7850  # Acero

# Esfuerzo admisible en Pa (tensión y compresión)
ALLOWABLE_STRESS = 150e6  # 150 MPa (factor de seguridad ~1.67 sobre fy=250MPa)

# Área de la sección transversal de las barras en m²
CROSS_SECTION_AREA = 0.001  # 10 cm² (ejemplo: tubo circular pequeño)

# ============================================================================
# GEOMETRÍA DEL PUENTE
# ============================================================================

# Luz del puente (distancia horizontal entre apoyos) en metros
BRIDGE_SPAN = 10.0

# Altura máxima permitida para nodos en metros
MAX_HEIGHT = 5.0

# Altura mínima permitida para nodos en metros
MIN_HEIGHT = 0.0

# Coordenadas de los nodos fijos (apoyos)
# Formato: [(x, y, restricciones), ...]
# restricciones: (restringir_x, restringir_y)
FIXED_NODES = [
    (0.0, 0.0, (True, True)),      # Apoyo izquierdo (empotrado)
    (BRIDGE_SPAN, 0.0, (False, True))  # Apoyo derecho (rodillo)
]

# Número de nodos móviles (que serán optimizados)
NUM_MOBILE_NODES = 5

# Límites espaciales para nodos móviles
# Formato: [(x_min, x_max, y_min, y_max), ...]
MOBILE_NODE_BOUNDS = [
    (1.0, 3.0, 0.5, MAX_HEIGHT),   # Nodo 1
    (3.0, 5.0, 0.5, MAX_HEIGHT),   # Nodo 2
    (4.5, 5.5, 0.5, MAX_HEIGHT),   # Nodo 3 (cerca del centro)
    (5.0, 7.0, 0.5, MAX_HEIGHT),   # Nodo 4
    (7.0, 9.0, 0.5, MAX_HEIGHT),   # Nodo 5
]

# ============================================================================
# CONECTIVIDAD DE BARRAS
# ============================================================================

# Definición de barras como pares de índices de nodos
# Los nodos fijos son 0 y 1, los móviles son 2, 3, 4, 5, 6
# Esta conectividad define la topología del truss (tipo Warren modificado)
BAR_CONNECTIVITY = [
    # Cordón inferior
    (0, 2),
    (2, 3),
    (3, 4),
    (4, 5),
    (5, 6),
    (6, 1),
    
    # Cordón superior (si los nodos móviles forman arco)
    (2, 3),
    (3, 4),
    (4, 5),
    (5, 6),
    
    # Diagonales
    (0, 3),
    (2, 4),
    (3, 5),
    (4, 6),
    (5, 1),
    
    # Montantes (verticales/inclinadas desde apoyos)
    (0, 2),
    (1, 6),
]

# ============================================================================
# CARGAS APLICADAS
# ============================================================================

# Cargas puntuales en nodos
# Formato: [(índice_nodo, fuerza_x, fuerza_y), ...]
# Fuerza en Newtons (positivo hacia arriba/derecha)
POINT_LOADS = [
    (4, 0.0, -50000.0),  # 50 kN hacia abajo en el nodo central (índice 4)
]

# ============================================================================
# RESTRICCIONES Y PENALIZACIONES
# ============================================================================

# Desplazamiento vertical máximo admisible (como fracción de la luz)
MAX_DISPLACEMENT_RATIO = 1.0 / 300.0  # L/300 (límite típico de servicio)

# Longitud mínima de barra en metros (para evitar barras degeneradas)
MIN_BAR_LENGTH = 0.5

# Longitud máxima de barra en metros
MAX_BAR_LENGTH = 15.0

# Pesos de penalización en la función de fitness
PENALTY_STRESS = 1000.0        # Penalización por exceder esfuerzo admisible
PENALTY_DISPLACEMENT = 500.0   # Penalización por exceder deformación admisible
PENALTY_INVALID = 10000.0      # Penalización por estructura inválida/inestable
PENALTY_BAR_LENGTH = 2000.0    # Penalización por barras fuera de límites de longitud

# ============================================================================
# CONFIGURACIÓN DEL SERVIDOR
# ============================================================================

# Puerto del servidor WebSocket
SERVER_PORT = 8000

# Host del servidor
SERVER_HOST = "0.0.0.0"

# Intervalo de actualización (cada cuántas generaciones enviar datos)
UPDATE_INTERVAL = 1  # Enviar cada generación

# ============================================================================
# FUNCIONES AUXILIARES
# ============================================================================

def get_total_nodes():
    """Retorna el número total de nodos (fijos + móviles)"""
    return len(FIXED_NODES) + NUM_MOBILE_NODES

def get_genome_length():
    """Retorna la longitud del genoma (2 coordenadas por nodo móvil)"""
    return NUM_MOBILE_NODES * 2

def validate_config():
    """Valida la configuración para detectar errores comunes"""
    errors = []
    
    if len(MOBILE_NODE_BOUNDS) != NUM_MOBILE_NODES:
        errors.append(f"MOBILE_NODE_BOUNDS tiene {len(MOBILE_NODE_BOUNDS)} elementos, "
                     f"pero NUM_MOBILE_NODES es {NUM_MOBILE_NODES}")
    
    total_nodes = get_total_nodes()
    for i, j in BAR_CONNECTIVITY:
        if i >= total_nodes or j >= total_nodes:
            errors.append(f"Barra ({i}, {j}) referencia nodos fuera de rango (total: {total_nodes})")
    
    for node_idx, fx, fy in POINT_LOADS:
        if node_idx >= total_nodes:
            errors.append(f"Carga en nodo {node_idx} fuera de rango (total: {total_nodes})")
    
    if errors:
        raise ValueError("Errores en configuración:\n" + "\n".join(errors))
    
    return True

# Validar configuración al importar
validate_config()
