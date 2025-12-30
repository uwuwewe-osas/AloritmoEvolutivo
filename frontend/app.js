/**
 * OPTIMIZACIÓN DE PUENTES - APLICACIÓN FRONTEND
 * 
 * Este archivo maneja:
 * - Conexión WebSocket con el backend
 * - Visualización del truss en canvas
 * - Controles interactivos
 * - Actualización de estadísticas
 * - Gráfico de evolución del fitness
 */

// ============================================================================
// ESTADO GLOBAL
// ============================================================================

let ws = null;
let isConnected = false;
let isRunning = false;
let isPaused = false;

let currentData = null;
let fitnessHistory = {
    best: [],
    avg: []
};

// ============================================================================
// ELEMENTOS DEL DOM
// ============================================================================

const elements = {
    // Canvas
    canvas: document.getElementById('trussCanvas'),
    fitnessChart: document.getElementById('fitnessChart'),

    // Botones
    startBtn: document.getElementById('startBtn'),
    pauseBtn: document.getElementById('pauseBtn'),
    resetBtn: document.getElementById('resetBtn'),

    // Parámetros
    populationSize: document.getElementById('populationSize'),
    numGenerations: document.getElementById('numGenerations'),
    crossoverProb: document.getElementById('crossoverProb'),
    mutationProb: document.getElementById('mutationProb'),

    // Valores de parámetros
    populationValue: document.getElementById('populationValue'),
    generationsValue: document.getElementById('generationsValue'),
    crossoverValue: document.getElementById('crossoverValue'),
    mutationValue: document.getElementById('mutationValue'),

    // Estadísticas
    statusIndicator: document.getElementById('statusIndicator'),
    generationStat: document.getElementById('generationStat'),
    bestFitnessStat: document.getElementById('bestFitnessStat'),
    avgFitnessStat: document.getElementById('avgFitnessStat'),
    weightStat: document.getElementById('weightStat'),
    stressStat: document.getElementById('stressStat'),
    displacementStat: document.getElementById('displacementStat'),
    validityStat: document.getElementById('validityStat')
};

// Contextos de canvas
const ctx = elements.canvas.getContext('2d');
const chartCtx = elements.fitnessChart.getContext('2d');

// ============================================================================
// INICIALIZACIÓN
// ============================================================================

function init() {
    setupCanvas();
    setupEventListeners();
    connectWebSocket();
    updateParameterDisplays();
}

function setupCanvas() {
    // Ajustar tamaño del canvas al contenedor
    const container = elements.canvas.parentElement;
    elements.canvas.width = container.clientWidth;
    elements.canvas.height = container.clientHeight;

    // Ajustar canvas del gráfico
    elements.fitnessChart.width = elements.fitnessChart.parentElement.clientWidth;
    elements.fitnessChart.height = 200;

    // Redibujar al cambiar tamaño de ventana
    window.addEventListener('resize', () => {
        elements.canvas.width = container.clientWidth;
        elements.canvas.height = container.clientHeight;
        if (currentData) {
            drawTruss(currentData);
        }
    });
}

function setupEventListeners() {
    // Botones
    elements.startBtn.addEventListener('click', startEvolution);
    elements.pauseBtn.addEventListener('click', togglePause);
    elements.resetBtn.addEventListener('click', resetEvolution);

    // Sliders de parámetros
    elements.populationSize.addEventListener('input', updateParameterDisplays);
    elements.numGenerations.addEventListener('input', updateParameterDisplays);
    elements.crossoverProb.addEventListener('input', updateParameterDisplays);
    elements.mutationProb.addEventListener('input', updateParameterDisplays);
}

function updateParameterDisplays() {
    elements.populationValue.textContent = elements.populationSize.value;
    elements.generationsValue.textContent = elements.numGenerations.value;
    elements.crossoverValue.textContent = parseFloat(elements.crossoverProb.value).toFixed(2);
    elements.mutationValue.textContent = parseFloat(elements.mutationProb.value).toFixed(2);
}

// ============================================================================
// WEBSOCKET
// ============================================================================

function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws`;

    ws = new WebSocket(wsUrl);

    ws.onopen = () => {
        console.log('WebSocket conectado');
        isConnected = true;
        updateStatusIndicator('connected');
    };

    ws.onmessage = (event) => {
        const message = JSON.parse(event.data);
        handleWebSocketMessage(message);
    };

    ws.onerror = (error) => {
        console.error('Error en WebSocket:', error);
        updateStatusIndicator('error');
    };

    ws.onclose = () => {
        console.log('WebSocket desconectado');
        isConnected = false;
        updateStatusIndicator('disconnected');

        // Intentar reconectar después de 3 segundos
        setTimeout(connectWebSocket, 3000);
    };
}

function handleWebSocketMessage(message) {
    switch (message.type) {
        case 'status':
            console.log('Estado:', message.message);
            if (message.running !== undefined) {
                isRunning = message.running;
                updateButtons();
            }
            if (message.paused !== undefined) {
                isPaused = message.paused;
                updateButtons();
            }
            break;

        case 'update':
            currentData = message.data;
            updateVisualization(currentData);
            updateStatistics(currentData);
            updateFitnessChart(currentData);
            break;

        case 'complete':
            console.log('Evolución completada');
            currentData = message.data;
            updateVisualization(currentData);
            updateStatistics(currentData);
            isRunning = false;
            updateButtons();
            updateStatusIndicator('connected');
            break;

        case 'error':
            console.error('Error del servidor:', message.message);
            alert('Error: ' + message.message);
            isRunning = false;
            updateButtons();
            break;
    }
}

// ============================================================================
// CONTROLES
// ============================================================================

function startEvolution() {
    if (!isConnected) {
        alert('No hay conexión con el servidor');
        return;
    }

    const params = {
        population_size: parseInt(elements.populationSize.value),
        num_generations: parseInt(elements.numGenerations.value),
        crossover_prob: parseFloat(elements.crossoverProb.value),
        mutation_prob: parseFloat(elements.mutationProb.value),
        tournament_size: 3,
        elitism_count: 2,
        random_seed: 42
    };

    ws.send(JSON.stringify({
        command: 'start',
        params: params
    }));

    isRunning = true;
    isPaused = false;
    fitnessHistory = { best: [], avg: [] };
    updateButtons();
    updateStatusIndicator('running');
}

function togglePause() {
    if (!isRunning) return;

    if (isPaused) {
        ws.send(JSON.stringify({ command: 'resume' }));
        isPaused = false;
    } else {
        ws.send(JSON.stringify({ command: 'pause' }));
        isPaused = true;
    }

    updateButtons();
}

function resetEvolution() {
    ws.send(JSON.stringify({ command: 'reset' }));

    isRunning = false;
    isPaused = false;
    currentData = null;
    fitnessHistory = { best: [], avg: [] };

    // Limpiar visualización
    ctx.clearRect(0, 0, elements.canvas.width, elements.canvas.height);
    chartCtx.clearRect(0, 0, elements.fitnessChart.width, elements.fitnessChart.height);

    // Resetear estadísticas
    elements.generationStat.textContent = '0';
    elements.bestFitnessStat.textContent = '-';
    elements.avgFitnessStat.textContent = '-';
    elements.weightStat.textContent = '- kg';
    elements.stressStat.textContent = '- MPa';
    elements.displacementStat.textContent = '- mm';
    elements.validityStat.textContent = '-';
    elements.validityStat.className = 'stat-value status-badge';

    updateButtons();
    updateStatusIndicator('connected');
}

function updateButtons() {
    elements.startBtn.disabled = isRunning;
    elements.pauseBtn.disabled = !isRunning;

    if (isPaused) {
        elements.pauseBtn.innerHTML = '<span class="btn-icon">▶</span> Reanudar';
    } else {
        elements.pauseBtn.innerHTML = '<span class="btn-icon">⏸</span> Pausar';
    }
}

function updateStatusIndicator(status) {
    elements.statusIndicator.className = 'status-indicator';

    switch (status) {
        case 'connected':
            elements.statusIndicator.classList.add('connected');
            elements.statusIndicator.querySelector('.status-text').textContent = 'Conectado';
            break;
        case 'running':
            elements.statusIndicator.classList.add('running');
            elements.statusIndicator.querySelector('.status-text').textContent = 'Evolucionando...';
            break;
        case 'disconnected':
            elements.statusIndicator.querySelector('.status-text').textContent = 'Desconectado';
            break;
        case 'error':
            elements.statusIndicator.querySelector('.status-text').textContent = 'Error';
            break;
    }
}

// ============================================================================
// VISUALIZACIÓN DEL TRUSS
// ============================================================================

function drawTruss(data) {
    const { nodes, bars, stresses, restraints, loads, max_allowed_stress } = data;

    if (!nodes || nodes.length === 0) return;

    // Limpiar canvas
    ctx.clearRect(0, 0, elements.canvas.width, elements.canvas.height);

    // Calcular límites y escala
    const padding = 50;
    const xs = nodes.map(n => n[0]);
    const ys = nodes.map(n => n[1]);
    const minX = Math.min(...xs);
    const maxX = Math.max(...xs);
    const minY = Math.min(...ys);
    const maxY = Math.max(...ys);

    const rangeX = maxX - minX;
    const rangeY = maxY - minY;
    const scale = Math.min(
        (elements.canvas.width - 2 * padding) / rangeX,
        (elements.canvas.height - 2 * padding) / rangeY
    );

    // Función para transformar coordenadas
    const toCanvasX = (x) => padding + (x - minX) * scale;
    const toCanvasY = (y) => elements.canvas.height - padding - (y - minY) * scale;

    // Dibujar barras
    bars.forEach((bar, idx) => {
        const [i, j] = bar;
        const stress = stresses[idx];
        const absStress = Math.abs(stress);

        // Color según esfuerzo
        const color = getStressColor(stress, max_allowed_stress);

        // Grosor según magnitud del esfuerzo
        const thickness = 2 + (absStress / max_allowed_stress) * 4;

        ctx.beginPath();
        ctx.moveTo(toCanvasX(nodes[i][0]), toCanvasY(nodes[i][1]));
        ctx.lineTo(toCanvasX(nodes[j][0]), toCanvasY(nodes[j][1]));
        ctx.strokeStyle = color;
        ctx.lineWidth = Math.min(thickness, 8);
        ctx.stroke();
    });

    // Dibujar cargas (flechas)
    loads.forEach((load, idx) => {
        const [fx, fy] = load;
        if (fx !== 0 || fy !== 0) {
            const x = toCanvasX(nodes[idx][0]);
            const y = toCanvasY(nodes[idx][1]);
            drawArrow(ctx, x, y, fx, fy, '#ffaa00');
        }
    });

    // Dibujar nodos
    nodes.forEach((node, idx) => {
        const x = toCanvasX(node[0]);
        const y = toCanvasY(node[1]);
        const [restrainX, restrainY] = restraints[idx];

        // Si es un apoyo, dibujar símbolo especial
        if (restrainX && restrainY) {
            drawSupport(ctx, x, y, 'fixed');
        } else if (restrainY) {
            drawSupport(ctx, x, y, 'roller');
        } else {
            // Nodo normal
            ctx.beginPath();
            ctx.arc(x, y, 6, 0, 2 * Math.PI);
            ctx.fillStyle = '#ffffff';
            ctx.fill();
            ctx.strokeStyle = '#00d4ff';
            ctx.lineWidth = 2;
            ctx.stroke();
        }
    });
}

function getStressColor(stress, maxAllowed) {
    const ratio = Math.abs(stress) / maxAllowed;

    if (stress < 0) {
        // Compresión (azul-verde)
        if (ratio < 0.3) return '#00ff88';
        if (ratio < 0.6) return '#00ccff';
        return '#0088ff';
    } else {
        // Tensión (amarillo-rojo)
        if (ratio < 0.3) return '#ffff00';
        if (ratio < 0.6) return '#ffaa00';
        if (ratio < 0.9) return '#ff6600';
        return '#ff3366';
    }
}

function drawSupport(ctx, x, y, type) {
    ctx.save();

    if (type === 'fixed') {
        // Apoyo fijo (triángulo)
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(x - 10, y + 15);
        ctx.lineTo(x + 10, y + 15);
        ctx.closePath();
        ctx.fillStyle = '#00d4ff';
        ctx.fill();
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 2;
        ctx.stroke();

        // Líneas de hatching
        for (let i = -10; i <= 10; i += 5) {
            ctx.beginPath();
            ctx.moveTo(x + i, y + 15);
            ctx.lineTo(x + i - 3, y + 20);
            ctx.strokeStyle = '#00d4ff';
            ctx.lineWidth = 2;
            ctx.stroke();
        }
    } else if (type === 'roller') {
        // Apoyo de rodillo (triángulo + círculos)
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(x - 10, y + 15);
        ctx.lineTo(x + 10, y + 15);
        ctx.closePath();
        ctx.fillStyle = '#7b2ff7';
        ctx.fill();
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 2;
        ctx.stroke();

        // Círculos debajo
        ctx.beginPath();
        ctx.arc(x - 5, y + 20, 3, 0, 2 * Math.PI);
        ctx.arc(x + 5, y + 20, 3, 0, 2 * Math.PI);
        ctx.fillStyle = '#ffffff';
        ctx.fill();
    }

    ctx.restore();
}

function drawArrow(ctx, x, y, fx, fy, color) {
    const scale = 0.5;
    const arrowLength = Math.sqrt(fx * fx + fy * fy) * scale;
    const angle = Math.atan2(-fy, fx); // Negativo porque canvas Y está invertido

    const endX = x + Math.cos(angle) * arrowLength;
    const endY = y - Math.sin(angle) * arrowLength;

    ctx.save();
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.lineWidth = 3;

    // Línea
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(endX, endY);
    ctx.stroke();

    // Punta de flecha
    ctx.beginPath();
    ctx.moveTo(endX, endY);
    ctx.lineTo(
        endX - 10 * Math.cos(angle - Math.PI / 6),
        endY + 10 * Math.sin(angle - Math.PI / 6)
    );
    ctx.lineTo(
        endX - 10 * Math.cos(angle + Math.PI / 6),
        endY + 10 * Math.sin(angle + Math.PI / 6)
    );
    ctx.closePath();
    ctx.fill();

    ctx.restore();
}

// ============================================================================
// ESTADÍSTICAS
// ============================================================================

function updateStatistics(data) {
    elements.generationStat.textContent = data.generation;
    elements.bestFitnessStat.textContent = data.best_fitness.toFixed(2);
    elements.avgFitnessStat.textContent = data.avg_fitness.toFixed(2);
    elements.weightStat.textContent = data.weight.toFixed(2) + ' kg';
    elements.stressStat.textContent = (data.max_stress / 1e6).toFixed(2) + ' MPa';
    elements.displacementStat.textContent = (data.max_displacement * 1000).toFixed(2) + ' mm';

    // Estado de validez
    if (data.is_valid) {
        elements.validityStat.textContent = 'Válido ✓';
        elements.validityStat.className = 'stat-value status-badge valid';
    } else {
        elements.validityStat.textContent = 'Inválido ✗';
        elements.validityStat.className = 'stat-value status-badge invalid';
    }
}


function updateVisualization(data) {
    drawTruss(data);
}

// ============================================================================
// GRÁFICO DE FITNESS
// ============================================================================

function updateFitnessChart(data) {
    if (data.history) {
        fitnessHistory.best = data.history.best_fitness;
        fitnessHistory.avg = data.history.avg_fitness;
    }

    drawFitnessChart();
}

function drawFitnessChart() {
    const width = elements.fitnessChart.width;
    const height = elements.fitnessChart.height;
    const padding = 40;

    chartCtx.clearRect(0, 0, width, height);

    if (fitnessHistory.best.length === 0) return;

    // Calcular límites
    const maxGen = fitnessHistory.best.length;
    const allValues = [...fitnessHistory.best, ...fitnessHistory.avg];
    const minFit = Math.min(...allValues);
    const maxFit = Math.max(...allValues);
    const rangeFit = maxFit - minFit || 1;

    // Funciones de escala
    const scaleX = (gen) => padding + (gen / maxGen) * (width - 2 * padding);
    const scaleY = (fit) => height - padding - ((fit - minFit) / rangeFit) * (height - 2 * padding);

    // Dibujar ejes
    chartCtx.strokeStyle = 'rgba(255, 255, 255, 0.2)';
    chartCtx.lineWidth = 1;
    chartCtx.beginPath();
    chartCtx.moveTo(padding, padding);
    chartCtx.lineTo(padding, height - padding);
    chartCtx.lineTo(width - padding, height - padding);
    chartCtx.stroke();

    // Dibujar línea de fitness promedio
    chartCtx.strokeStyle = 'rgba(255, 170, 0, 0.6)';
    chartCtx.lineWidth = 2;
    chartCtx.beginPath();
    fitnessHistory.avg.forEach((fit, gen) => {
        const x = scaleX(gen);
        const y = scaleY(fit);
        if (gen === 0) chartCtx.moveTo(x, y);
        else chartCtx.lineTo(x, y);
    });
    chartCtx.stroke();

    // Dibujar línea de mejor fitness
    chartCtx.strokeStyle = '#00d4ff';
    chartCtx.lineWidth = 3;
    chartCtx.beginPath();
    fitnessHistory.best.forEach((fit, gen) => {
        const x = scaleX(gen);
        const y = scaleY(fit);
        if (gen === 0) chartCtx.moveTo(x, y);
        else chartCtx.lineTo(x, y);
    });
    chartCtx.stroke();

    // Etiquetas
    chartCtx.fillStyle = 'rgba(255, 255, 255, 0.7)';
    chartCtx.font = '12px Inter';
    chartCtx.fillText('Generación', width / 2 - 30, height - 10);

    chartCtx.save();
    chartCtx.translate(15, height / 2);
    chartCtx.rotate(-Math.PI / 2);
    chartCtx.fillText('Fitness', -30, 0);
    chartCtx.restore();
}

// ============================================================================
// INICIO
// ============================================================================

// Iniciar aplicación cuando el DOM esté listo
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}
