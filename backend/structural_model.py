"""
Modelo estructural de truss 2D (armadura plana).
Implementa el análisis matricial de estructuras usando el método de rigidez directa.

Este módulo contiene las clases para representar nodos, barras y el sistema completo
del truss, así como los métodos para calcular desplazamientos, esfuerzos y validar
la estabilidad estructural.
"""

import numpy as np
from typing import List, Tuple, Optional
import warnings

# Suprimir warnings de numpy para matrices singulares (las manejaremos explícitamente)
warnings.filterwarnings('ignore', category=RuntimeWarning)


class Node:
    """
    Representa un nodo (punto) en el truss 2D.
    
    Attributes:
        x (float): Coordenada x del nodo en metros
        y (float): Coordenada y del nodo en metros
        restraints (tuple): (restrain_x, restrain_y) - True si el grado de libertad está restringido
        loads (tuple): (force_x, force_y) - Fuerzas aplicadas en el nodo en Newtons
        displacements (tuple): (disp_x, disp_y) - Desplazamientos calculados en metros
    """
    
    def __init__(self, x: float, y: float, restraints: Tuple[bool, bool] = (False, False)):
        self.x = x
        self.y = y
        self.restraints = restraints  # (restrain_x, restrain_y)
        self.loads = (0.0, 0.0)  # (force_x, force_y)
        self.displacements = (0.0, 0.0)  # Calculado después del análisis
    
    def set_load(self, fx: float, fy: float):
        """Establece las fuerzas aplicadas en el nodo"""
        self.loads = (fx, fy)
    
    def get_position(self) -> Tuple[float, float]:
        """Retorna la posición del nodo"""
        return (self.x, self.y)
    
    def is_fixed(self) -> bool:
        """Retorna True si el nodo está completamente restringido"""
        return self.restraints[0] and self.restraints[1]


class Bar:
    """
    Representa una barra (elemento) conectando dos nodos en el truss 2D.
    
    Attributes:
        node_i (int): Índice del nodo inicial
        node_j (int): Índice del nodo final
        area (float): Área de la sección transversal en m²
        E (float): Módulo de elasticidad en Pa
        length (float): Longitud de la barra en metros (calculada)
        angle (float): Ángulo de la barra respecto al eje x en radianes (calculado)
        stress (float): Esfuerzo axial en Pa (calculado después del análisis)
    """
    
    def __init__(self, node_i: int, node_j: int, area: float, E: float):
        self.node_i = node_i
        self.node_j = node_j
        self.area = area
        self.E = E
        self.length = 0.0
        self.angle = 0.0
        self.stress = 0.0
        self.force = 0.0  # Fuerza axial en N
    
    def compute_geometry(self, nodes: List[Node]):
        """
        Calcula la longitud y ángulo de la barra dados los nodos.
        
        Args:
            nodes: Lista de nodos del truss
        """
        ni = nodes[self.node_i]
        nj = nodes[self.node_j]
        
        dx = nj.x - ni.x
        dy = nj.y - ni.y
        
        self.length = np.sqrt(dx**2 + dy**2)
        self.angle = np.arctan2(dy, dx)
    
    def get_stiffness_matrix(self) -> np.ndarray:
        """
        Calcula la matriz de rigidez local de la barra en coordenadas globales.
        
        Para una barra 2D con rigidez axial EA/L:
        K_local = (EA/L) * [c²   cs  -c²  -cs ]
                           [cs   s²  -cs  -s² ]
                           [-c² -cs   c²   cs ]
                           [-cs -s²   cs   s² ]
        
        donde c = cos(θ), s = sin(θ)
        
        Returns:
            Matriz de rigidez 4x4 (2 DOF por nodo)
        """
        if self.length == 0:
            return np.zeros((4, 4))
        
        c = np.cos(self.angle)
        s = np.sin(self.angle)
        
        k = (self.area * self.E) / self.length
        
        K = k * np.array([
            [ c*c,  c*s, -c*c, -c*s],
            [ c*s,  s*s, -c*s, -s*s],
            [-c*c, -c*s,  c*c,  c*s],
            [-c*s, -s*s,  c*s,  s*s]
        ])
        
        return K
    
    def compute_stress(self, nodes: List[Node]) -> float:
        """
        Calcula el esfuerzo axial en la barra después del análisis.
        
        σ = (E/L) * [-c, -s, c, s] · [u_i, v_i, u_j, v_j]
        
        donde u, v son los desplazamientos de los nodos
        
        Args:
            nodes: Lista de nodos con desplazamientos calculados
            
        Returns:
            Esfuerzo axial en Pa (positivo = tensión, negativo = compresión)
        """
        if self.length == 0:
            return 0.0
        
        ni = nodes[self.node_i]
        nj = nodes[self.node_j]
        
        c = np.cos(self.angle)
        s = np.sin(self.angle)
        
        # Vector de desplazamientos
        u = np.array([ni.displacements[0], ni.displacements[1],
                      nj.displacements[0], nj.displacements[1]])
        
        # Deformación axial: ε = (1/L) * [-c, -s, c, s] · u
        strain = (1.0 / self.length) * np.dot(np.array([-c, -s, c, s]), u)
        
        # Esfuerzo: σ = E * ε
        self.stress = self.E * strain
        
        # Fuerza axial: F = σ * A
        self.force = self.stress * self.area
        
        return self.stress


class Truss:
    """
    Representa un sistema completo de truss 2D.
    
    Implementa el método de rigidez directa para análisis estructural:
    1. Ensambla la matriz de rigidez global
    2. Aplica condiciones de contorno (restricciones)
    3. Resuelve el sistema K·u = F para obtener desplazamientos
    4. Calcula esfuerzos en cada barra
    """
    
    def __init__(self, nodes: List[Node], bars: List[Bar]):
        self.nodes = nodes
        self.bars = bars
        self.is_valid = True
        self.error_message = ""
    
    def analyze(self) -> bool:
        """
        Realiza el análisis estructural completo.
        
        Returns:
            True si el análisis fue exitoso, False si la estructura es inválida
        """
        try:
            # 1. Calcular geometría de todas las barras
            for bar in self.bars:
                bar.compute_geometry(self.nodes)
            
            # 2. Ensamblar matriz de rigidez global
            n_nodes = len(self.nodes)
            n_dof = 2 * n_nodes  # 2 grados de libertad por nodo (x, y)
            
            K_global = np.zeros((n_dof, n_dof))
            
            for bar in self.bars:
                K_bar = bar.get_stiffness_matrix()
                
                # Índices globales de los DOF de la barra
                dofs = [
                    2 * bar.node_i,      # u_i
                    2 * bar.node_i + 1,  # v_i
                    2 * bar.node_j,      # u_j
                    2 * bar.node_j + 1   # v_j
                ]
                
                # Ensamblar en la matriz global
                for i in range(4):
                    for j in range(4):
                        K_global[dofs[i], dofs[j]] += K_bar[i, j]
            
            # 3. Construir vector de fuerzas
            F = np.zeros(n_dof)
            for i, node in enumerate(self.nodes):
                F[2*i] = node.loads[0]
                F[2*i + 1] = node.loads[1]
            
            # 4. Aplicar condiciones de contorno (método de penalización)
            # Identificar DOF restringidos
            restrained_dofs = []
            for i, node in enumerate(self.nodes):
                if node.restraints[0]:  # x restringido
                    restrained_dofs.append(2*i)
                if node.restraints[1]:  # y restringido
                    restrained_dofs.append(2*i + 1)
            
            # Método de penalización: multiplicar diagonal por un factor grande
            penalty = 1e15
            for dof in restrained_dofs:
                K_global[dof, dof] += penalty
            
            # 5. Resolver sistema K·u = F
            try:
                u = np.linalg.solve(K_global, F)
            except np.linalg.LinAlgError:
                self.is_valid = False
                self.error_message = "Matriz de rigidez singular - estructura inestable"
                return False
            
            # Verificar si la solución es válida (no NaN o Inf)
            if np.any(np.isnan(u)) or np.any(np.isinf(u)):
                self.is_valid = False
                self.error_message = "Solución inválida - estructura inestable"
                return False
            
            # 6. Guardar desplazamientos en los nodos
            for i, node in enumerate(self.nodes):
                node.displacements = (u[2*i], u[2*i + 1])
            
            # 7. Calcular esfuerzos en las barras
            for bar in self.bars:
                bar.compute_stress(self.nodes)
            
            self.is_valid = True
            return True
            
        except Exception as e:
            self.is_valid = False
            self.error_message = f"Error en análisis: {str(e)}"
            return False
    
    def get_total_weight(self, density: float) -> float:
        """
        Calcula el peso total del truss.
        
        Peso = densidad * área * suma(longitudes)
        
        Args:
            density: Densidad del material en kg/m³
            
        Returns:
            Peso total en kg
        """
        total_length = sum(bar.length for bar in self.bars)
        # Asumimos que todas las barras tienen la misma área
        area = self.bars[0].area if self.bars else 0.0
        weight = density * area * total_length
        return weight
    
    def get_max_stress(self) -> float:
        """
        Retorna el esfuerzo máximo (en valor absoluto) en cualquier barra.
        
        Returns:
            Esfuerzo máximo en Pa
        """
        if not self.bars:
            return 0.0
        return max(abs(bar.stress) for bar in self.bars)
    
    def get_max_displacement(self) -> float:
        """
        Retorna el desplazamiento máximo (en valor absoluto) en cualquier nodo.
        
        Returns:
            Desplazamiento máximo en metros
        """
        max_disp = 0.0
        for node in self.nodes:
            disp_magnitude = np.sqrt(node.displacements[0]**2 + node.displacements[1]**2)
            max_disp = max(max_disp, disp_magnitude)
        return max_disp
    
    def get_max_vertical_displacement(self) -> float:
        """
        Retorna el desplazamiento vertical máximo (en valor absoluto).
        
        Returns:
            Desplazamiento vertical máximo en metros
        """
        return max(abs(node.displacements[1]) for node in self.nodes)
    
    def check_bar_lengths(self, min_length: float, max_length: float) -> Tuple[bool, int]:
        """
        Verifica que todas las barras estén dentro de los límites de longitud.
        
        Args:
            min_length: Longitud mínima permitida en metros
            max_length: Longitud máxima permitida en metros
            
        Returns:
            (todas_válidas, número_de_violaciones)
        """
        violations = 0
        for bar in self.bars:
            if bar.length < min_length or bar.length > max_length:
                violations += 1
        return (violations == 0, violations)


def create_truss_from_genome(genome: np.ndarray, 
                             fixed_nodes: List[Tuple[float, float, Tuple[bool, bool]]],
                             bar_connectivity: List[Tuple[int, int]],
                             point_loads: List[Tuple[int, float, float]],
                             area: float,
                             E: float) -> Truss:
    """
    Crea un objeto Truss a partir de un genoma (coordenadas de nodos móviles).
    
    Args:
        genome: Array 1D con [x1, y1, x2, y2, ..., xn, yn] de nodos móviles
        fixed_nodes: Lista de nodos fijos [(x, y, (restrain_x, restrain_y)), ...]
        bar_connectivity: Lista de pares de índices de nodos [(i, j), ...]
        point_loads: Lista de cargas puntuales [(node_idx, fx, fy), ...]
        area: Área de sección transversal de las barras
        E: Módulo de elasticidad
        
    Returns:
        Objeto Truss configurado
    """
    # Crear nodos fijos
    nodes = []
    for x, y, restraints in fixed_nodes:
        nodes.append(Node(x, y, restraints))
    
    # Crear nodos móviles desde el genoma
    n_mobile = len(genome) // 2
    for i in range(n_mobile):
        x = genome[2*i]
        y = genome[2*i + 1]
        nodes.append(Node(x, y, (False, False)))
    
    # Aplicar cargas
    for node_idx, fx, fy in point_loads:
        if node_idx < len(nodes):
            nodes[node_idx].set_load(fx, fy)
    
    # Crear barras
    bars = []
    for i, j in bar_connectivity:
        if i < len(nodes) and j < len(nodes):
            bars.append(Bar(i, j, area, E))
    
    return Truss(nodes, bars)
