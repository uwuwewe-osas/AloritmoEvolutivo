"""
Servidor FastAPI con WebSocket para comunicación en tiempo real.

Este servidor:
1. Sirve el frontend estático
2. Maneja conexiones WebSocket para streaming de datos de evolución
3. Controla la ejecución del algoritmo genético (start, pause, resume, reset)
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import asyncio
import json
import numpy as np
from pathlib import Path
from typing import Optional

from .genetic_algorithm import GeneticAlgorithm
from . import config

app = FastAPI(title="Bridge Optimization with Genetic Algorithms")

# Estado global del algoritmo
ga: Optional[GeneticAlgorithm] = None
is_running = False
is_paused = False
should_stop = False


def serialize_data(ga: GeneticAlgorithm) -> dict:
    """
    Serializa los datos del algoritmo genético para enviar por WebSocket.
    
    Args:
        ga: Instancia del algoritmo genético
        
    Returns:
        Diccionario con datos serializables a JSON
    """
    stats = ga.get_statistics()
    
    # Obtener el mejor individuo
    best_ind = ga.best_individual if ga.best_individual else ga.population[0]
    
    if not best_ind or not best_ind.truss:
        return {
            'generation': ga.generation,
            'best_fitness': float('-inf'),
            'avg_fitness': 0,
            'nodes': [],
            'bars': [],
            'stresses': [],
            'weight': 0,
            'max_stress': 0,
            'max_displacement': 0,
            'is_valid': False
        }
    
    truss = best_ind.truss
    
    # Extraer coordenadas de nodos
    nodes = [[float(node.x), float(node.y)] for node in truss.nodes]
    
    # Extraer conectividad de barras
    bars = [[int(bar.node_i), int(bar.node_j)] for bar in truss.bars]
    
    # Extraer esfuerzos (normalizados para visualización)
    stresses = [float(bar.stress) for bar in truss.bars]
    
    # Extraer información adicional
    weight = float(truss.get_total_weight(config.DENSITY))
    max_stress = float(truss.get_max_stress())
    max_displacement = float(truss.get_max_vertical_displacement())
    
    # Extraer restricciones de nodos (para dibujar apoyos)
    restraints = [[bool(node.restraints[0]), bool(node.restraints[1])] for node in truss.nodes]
    
    # Extraer cargas
    loads = [[float(node.loads[0]), float(node.loads[1])] for node in truss.nodes]
    
    return {
        'generation': int(ga.generation),
        'best_fitness': float(stats.get('best_fitness', 0)),
        'avg_fitness': float(stats.get('avg_fitness', 0)),
        'worst_fitness': float(stats.get('worst_fitness', 0)),
        'nodes': nodes,
        'bars': bars,
        'stresses': stresses,
        'weight': weight,
        'max_stress': max_stress,
        'max_displacement': max_displacement,
        'max_allowed_stress': float(config.ALLOWABLE_STRESS),
        'max_allowed_displacement': float(config.BRIDGE_SPAN * config.MAX_DISPLACEMENT_RATIO),
        'is_valid': bool(truss.is_valid),
        'restraints': restraints,
        'loads': loads,
        'history': {
            'best_fitness': [float(x) for x in ga.history['best_fitness']],
            'avg_fitness': [float(x) for x in ga.history['avg_fitness']]
        }
    }




@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    Endpoint WebSocket para comunicación en tiempo real.
    
    Comandos aceptados:
    - {"command": "start", "params": {...}} - Inicia la evolución
    - {"command": "pause"} - Pausa la evolución
    - {"command": "resume"} - Reanuda la evolución
    - {"command": "reset"} - Reinicia el algoritmo
    - {"command": "stop"} - Detiene la evolución
    """
    global ga, is_running, is_paused, should_stop
    
    await websocket.accept()
    
    try:
        while True:
            # Recibir comando del cliente
            data = await websocket.receive_text()
            message = json.loads(data)
            command = message.get('command', '')
            
            if command == 'start':
                # Iniciar nueva evolución
                params = message.get('params', {})
                
                # Crear nueva instancia del GA con parámetros personalizados
                ga = GeneticAlgorithm(
                    pop_size=params.get('population_size', config.POPULATION_SIZE),
                    num_generations=params.get('num_generations', config.NUM_GENERATIONS),
                    crossover_prob=params.get('crossover_prob', config.CROSSOVER_PROBABILITY),
                    mutation_prob=params.get('mutation_prob', config.MUTATION_PROBABILITY),
                    tournament_size=params.get('tournament_size', config.TOURNAMENT_SIZE),
                    elitism_count=params.get('elitism_count', config.ELITISM_COUNT),
                    random_seed=params.get('random_seed', config.RANDOM_SEED)
                )
                
                ga.initialize()
                is_running = True
                is_paused = False
                should_stop = False
                
                # Enviar confirmación
                await websocket.send_json({
                    'type': 'status',
                    'message': 'Evolution started',
                    'running': True
                })
                
                # Ejecutar evolución en background
                asyncio.create_task(run_evolution(websocket))
            
            elif command == 'pause':
                is_paused = True
                await websocket.send_json({
                    'type': 'status',
                    'message': 'Evolution paused',
                    'paused': True
                })
            
            elif command == 'resume':
                is_paused = False
                await websocket.send_json({
                    'type': 'status',
                    'message': 'Evolution resumed',
                    'paused': False
                })
            
            elif command == 'reset':
                should_stop = True
                is_running = False
                is_paused = False
                ga = None
                await websocket.send_json({
                    'type': 'status',
                    'message': 'Evolution reset',
                    'running': False
                })
            
            elif command == 'stop':
                should_stop = True
                await websocket.send_json({
                    'type': 'status',
                    'message': 'Evolution stopped',
                    'running': False
                })
    
    except WebSocketDisconnect:
        print("Client disconnected")
        should_stop = True
        is_running = False


async def run_evolution(websocket: WebSocket):
    """
    Ejecuta el algoritmo genético y envía actualizaciones por WebSocket.
    
    Args:
        websocket: Conexión WebSocket activa
    """
    global ga, is_running, is_paused, should_stop
    
    try:
        while ga.generation < ga.num_generations and not should_stop:
            # Esperar si está pausado
            while is_paused and not should_stop:
                await asyncio.sleep(0.1)
            
            if should_stop:
                break
            
            # Evolucionar una generación
            ga.evolve_generation()
            
            # Serializar y enviar datos
            data = serialize_data(ga)
            await websocket.send_json({
                'type': 'update',
                'data': data
            })
            
            # Pequeña pausa para no saturar el WebSocket
            await asyncio.sleep(0.05)
        
        # Enviar mensaje de finalización
        if not should_stop:
            await websocket.send_json({
                'type': 'complete',
                'message': 'Evolution completed',
                'data': serialize_data(ga)
            })
        
        is_running = False
    
    except Exception as e:
        print(f"Error during evolution: {e}")
        await websocket.send_json({
            'type': 'error',
            'message': str(e)
        })
        is_running = False


# Montar archivos estáticos del frontend
frontend_path = Path(__file__).parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")


@app.get("/")
async def read_root():
    """Sirve el archivo HTML principal"""
    frontend_path = Path(__file__).parent.parent / "frontend" / "index.html"
    if frontend_path.exists():
        return FileResponse(str(frontend_path))
    else:
        return {"message": "Frontend not found. Please ensure frontend/index.html exists."}


@app.get("/health")
async def health_check():
    """Endpoint de salud para verificar que el servidor está funcionando"""
    return {
        "status": "healthy",
        "ga_running": is_running,
        "ga_paused": is_paused,
        "current_generation": ga.generation if ga else 0
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=config.SERVER_HOST, port=config.SERVER_PORT)
