"""
Implementación del algoritmo genético para optimización de puentes.

Este módulo contiene todas las funciones necesarias para el algoritmo evolutivo:
- Inicialización de población
- Evaluación de fitness
- Operadores de selección (torneo)
- Operadores de cruce (BLX-alpha)
- Operadores de mutación (gaussiana)
- Evolución de generaciones
"""

import numpy as np
from typing import List, Tuple, Callable, Optional
from .structural_model import create_truss_from_genome, Truss
from . import config


class Individual:
    """
    Representa un individuo en la población del algoritmo genético.
    
    Attributes:
        genome (np.ndarray): Coordenadas de nodos móviles [x1, y1, x2, y2, ..., xn, yn]
        fitness (float): Valor de fitness (mayor es mejor)
        truss (Truss): Objeto Truss evaluado (None hasta que se evalúe)
    """
    
    def __init__(self, genome: np.ndarray):
        self.genome = genome.copy()
        self.fitness = -np.inf
        self.truss: Optional[Truss] = None
        self.evaluated = False
    
    def __lt__(self, other):
        """Permite ordenar individuos por fitness"""
        return self.fitness < other.fitness
    
    def __repr__(self):
        return f"Individual(fitness={self.fitness:.2f})"


def initialize_population(pop_size: int, bounds: List[Tuple[float, float, float, float]]) -> List[Individual]:
    """
    Crea una población inicial aleatoria.
    
    Args:
        pop_size: Tamaño de la población
        bounds: Lista de límites [(x_min, x_max, y_min, y_max), ...] para cada nodo móvil
        
    Returns:
        Lista de individuos con genomas aleatorios
    """
    population = []
    
    for _ in range(pop_size):
        genome = []
        for x_min, x_max, y_min, y_max in bounds:
            x = np.random.uniform(x_min, x_max)
            y = np.random.uniform(y_min, y_max)
            genome.extend([x, y])
        
        population.append(Individual(np.array(genome)))
    
    return population


def evaluate_fitness(individual: Individual) -> float:
    """
    Evalúa el fitness de un individuo.
    
    La función de fitness busca MINIMIZAR el peso mientras se cumplen las restricciones.
    Como el algoritmo genético maximiza, usamos fitness negativo.
    
    fitness = -peso - penalizaciones
    
    Penalizaciones:
    - Esfuerzos que exceden el límite admisible
    - Deformaciones que exceden el límite admisible
    - Estructura inválida o inestable
    - Barras fuera de límites de longitud
    
    Args:
        individual: Individuo a evaluar
        
    Returns:
        Valor de fitness (mayor es mejor)
    """
    # Crear truss desde el genoma
    truss = create_truss_from_genome(
        individual.genome,
        config.FIXED_NODES,
        config.BAR_CONNECTIVITY,
        config.POINT_LOADS,
        config.CROSS_SECTION_AREA,
        config.YOUNGS_MODULUS
    )
    
    # Guardar referencia al truss
    individual.truss = truss
    
    # Intentar analizar la estructura
    success = truss.analyze()
    
    # Si la estructura es inválida, aplicar penalización severa
    if not success:
        individual.fitness = -config.PENALTY_INVALID
        individual.evaluated = True
        return individual.fitness
    
    # Calcular peso (objetivo a minimizar)
    weight = truss.get_total_weight(config.DENSITY)
    
    # Inicializar fitness como peso negativo
    fitness = -weight
    
    # Penalización por esfuerzos excesivos
    max_stress = truss.get_max_stress()
    if max_stress > config.ALLOWABLE_STRESS:
        stress_violation = max_stress - config.ALLOWABLE_STRESS
        fitness -= config.PENALTY_STRESS * (stress_violation / config.ALLOWABLE_STRESS)
    
    # Penalización por deformaciones excesivas
    max_displacement = truss.get_max_vertical_displacement()
    max_allowed_disp = config.BRIDGE_SPAN * config.MAX_DISPLACEMENT_RATIO
    if max_displacement > max_allowed_disp:
        disp_violation = max_displacement - max_allowed_disp
        fitness -= config.PENALTY_DISPLACEMENT * (disp_violation / max_allowed_disp)
    
    # Penalización por longitudes de barra inválidas
    valid_lengths, num_violations = truss.check_bar_lengths(
        config.MIN_BAR_LENGTH,
        config.MAX_BAR_LENGTH
    )
    if not valid_lengths:
        fitness -= config.PENALTY_BAR_LENGTH * num_violations
    
    individual.fitness = fitness
    individual.evaluated = True
    
    return fitness



def tournament_selection(population: List[Individual], tournament_size: int) -> Individual:
    """
    Selección por torneo: elige aleatoriamente k individuos y retorna el mejor.
    
    Args:
        population: Población actual
        tournament_size: Número de individuos en el torneo
        
    Returns:
        Individuo ganador del torneo
    """
    tournament = np.random.choice(population, size=tournament_size, replace=False)
    winner = max(tournament, key=lambda ind: ind.fitness)
    return winner


def blx_alpha_crossover(parent1: Individual, parent2: Individual, alpha: float = 0.5) -> Tuple[Individual, Individual]:
    """
    Cruce BLX-alpha (Blend Crossover).
    
    Para cada gen, el hijo se genera en el rango:
    [min(p1, p2) - alpha*d, max(p1, p2) + alpha*d]
    donde d = |p1 - p2|
    
    Args:
        parent1: Primer padre
        parent2: Segundo padre
        alpha: Parámetro de expansión del rango
        
    Returns:
        Dos hijos
    """
    g1 = parent1.genome
    g2 = parent2.genome
    
    child1_genome = np.zeros_like(g1)
    child2_genome = np.zeros_like(g2)
    
    for i in range(len(g1)):
        min_val = min(g1[i], g2[i])
        max_val = max(g1[i], g2[i])
        d = max_val - min_val
        
        lower = min_val - alpha * d
        upper = max_val + alpha * d
        
        child1_genome[i] = np.random.uniform(lower, upper)
        child2_genome[i] = np.random.uniform(lower, upper)
    
    # Aplicar límites de los bounds
    child1_genome = clip_to_bounds(child1_genome, config.MOBILE_NODE_BOUNDS)
    child2_genome = clip_to_bounds(child2_genome, config.MOBILE_NODE_BOUNDS)
    
    return Individual(child1_genome), Individual(child2_genome)


def gaussian_mutation(individual: Individual, mutation_rate: float, sigma: float) -> Individual:
    """
    Mutación gaussiana: añade ruido gaussiano a cada gen con cierta probabilidad.
    
    Args:
        individual: Individuo a mutar
        mutation_rate: Probabilidad de mutar cada gen
        sigma: Desviación estándar de la mutación (como fracción del rango)
        
    Returns:
        Individuo mutado
    """
    genome = individual.genome.copy()
    bounds = config.MOBILE_NODE_BOUNDS
    
    for i in range(len(genome) // 2):
        # Para cada nodo (x, y)
        x_min, x_max, y_min, y_max = bounds[i]
        
        # Mutar x
        if np.random.random() < mutation_rate:
            x_range = x_max - x_min
            genome[2*i] += np.random.normal(0, sigma * x_range)
        
        # Mutar y
        if np.random.random() < mutation_rate:
            y_range = y_max - y_min
            genome[2*i + 1] += np.random.normal(0, sigma * y_range)
    
    # Aplicar límites
    genome = clip_to_bounds(genome, bounds)
    
    return Individual(genome)


def clip_to_bounds(genome: np.ndarray, bounds: List[Tuple[float, float, float, float]]) -> np.ndarray:
    """
    Recorta el genoma para que esté dentro de los límites permitidos.
    
    Args:
        genome: Genoma a recortar
        bounds: Límites [(x_min, x_max, y_min, y_max), ...]
        
    Returns:
        Genoma recortado
    """
    clipped = genome.copy()
    
    for i in range(len(bounds)):
        x_min, x_max, y_min, y_max = bounds[i]
        
        # Recortar x
        clipped[2*i] = np.clip(clipped[2*i], x_min, x_max)
        
        # Recortar y
        clipped[2*i + 1] = np.clip(clipped[2*i + 1], y_min, y_max)
    
    return clipped


class GeneticAlgorithm:
    """
    Clase principal del algoritmo genético.
    """
    
    def __init__(self,
                 pop_size: int = config.POPULATION_SIZE,
                 num_generations: int = config.NUM_GENERATIONS,
                 crossover_prob: float = config.CROSSOVER_PROBABILITY,
                 mutation_prob: float = config.MUTATION_PROBABILITY,
                 tournament_size: int = config.TOURNAMENT_SIZE,
                 elitism_count: int = config.ELITISM_COUNT,
                 random_seed: Optional[int] = config.RANDOM_SEED):
        """
        Inicializa el algoritmo genético.
        
        Args:
            pop_size: Tamaño de la población
            num_generations: Número de generaciones
            crossover_prob: Probabilidad de cruce
            mutation_prob: Probabilidad de mutación
            tournament_size: Tamaño del torneo para selección
            elitism_count: Número de mejores individuos que pasan directamente
            random_seed: Semilla para reproducibilidad
        """
        self.pop_size = pop_size
        self.num_generations = num_generations
        self.crossover_prob = crossover_prob
        self.mutation_prob = mutation_prob
        self.tournament_size = tournament_size
        self.elitism_count = elitism_count
        
        if random_seed is not None:
            np.random.seed(random_seed)
        
        self.population: List[Individual] = []
        self.generation = 0
        self.best_individual: Optional[Individual] = None
        self.history = {
            'best_fitness': [],
            'avg_fitness': [],
            'worst_fitness': []
        }
    
    def initialize(self):
        """Inicializa la población"""
        self.population = initialize_population(self.pop_size, config.MOBILE_NODE_BOUNDS)
        self.generation = 0
        self.best_individual = None
        self.history = {
            'best_fitness': [],
            'avg_fitness': [],
            'worst_fitness': []
        }
    
    def evaluate_population(self):
        """Evalúa todos los individuos de la población"""
        for individual in self.population:
            if not individual.evaluated:
                evaluate_fitness(individual)
    
    def evolve_generation(self):
        """Evoluciona una generación completa"""
        # Evaluar población actual
        self.evaluate_population()
        
        # Ordenar por fitness (mejor primero)
        self.population.sort(reverse=True, key=lambda ind: ind.fitness)
        
        # Actualizar mejor individuo
        if self.best_individual is None or self.population[0].fitness > self.best_individual.fitness:
            self.best_individual = Individual(self.population[0].genome)
            self.best_individual.fitness = self.population[0].fitness
            self.best_individual.truss = self.population[0].truss
        
        # Registrar estadísticas
        fitnesses = [ind.fitness for ind in self.population]
        self.history['best_fitness'].append(max(fitnesses))
        self.history['avg_fitness'].append(np.mean(fitnesses))
        self.history['worst_fitness'].append(min(fitnesses))
        
        # Crear nueva población
        new_population = []
        
        # Elitismo: copiar los mejores individuos
        for i in range(self.elitism_count):
            elite = Individual(self.population[i].genome)
            elite.fitness = self.population[i].fitness
            elite.truss = self.population[i].truss
            elite.evaluated = True
            new_population.append(elite)
        
        # Generar el resto de la población
        while len(new_population) < self.pop_size:
            # Selección
            parent1 = tournament_selection(self.population, self.tournament_size)
            parent2 = tournament_selection(self.population, self.tournament_size)
            
            # Cruce
            if np.random.random() < self.crossover_prob:
                child1, child2 = blx_alpha_crossover(parent1, parent2, config.CROSSOVER_ALPHA)
            else:
                child1 = Individual(parent1.genome)
                child2 = Individual(parent2.genome)
            
            # Mutación
            if np.random.random() < self.mutation_prob:
                child1 = gaussian_mutation(child1, self.mutation_prob, config.MUTATION_SIGMA)
            
            if np.random.random() < self.mutation_prob:
                child2 = gaussian_mutation(child2, self.mutation_prob, config.MUTATION_SIGMA)
            
            new_population.append(child1)
            if len(new_population) < self.pop_size:
                new_population.append(child2)
        
        self.population = new_population
        self.generation += 1
    
    def run(self, callback: Optional[Callable] = None) -> Individual:
        """
        Ejecuta el algoritmo genético completo.
        
        Args:
            callback: Función opcional a llamar después de cada generación
                     callback(ga, generation)
        
        Returns:
            Mejor individuo encontrado
        """
        self.initialize()
        
        for gen in range(self.num_generations):
            self.evolve_generation()
            
            if callback:
                callback(self, gen)
        
        return self.best_individual
    
    def get_statistics(self) -> dict:
        """
        Retorna estadísticas de la generación actual.
        
        Returns:
            Diccionario con estadísticas
        """
        if not self.population:
            return {}
        
        fitnesses = [ind.fitness for ind in self.population if ind.evaluated]
        
        if not fitnesses:
            return {}
        
        best_ind = self.population[0] if self.population[0].evaluated else None
        
        stats = {
            'generation': self.generation,
            'best_fitness': max(fitnesses),
            'avg_fitness': np.mean(fitnesses),
            'worst_fitness': min(fitnesses),
            'std_fitness': np.std(fitnesses)
        }
        
        if best_ind and best_ind.truss:
            stats['best_weight'] = best_ind.truss.get_total_weight(config.DENSITY)
            stats['best_max_stress'] = best_ind.truss.get_max_stress()
            stats['best_max_displacement'] = best_ind.truss.get_max_vertical_displacement()
            stats['best_is_valid'] = best_ind.truss.is_valid
        
        return stats
