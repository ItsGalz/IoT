// monitoreo/static/monitoreo/js/charts.js

class DashboardCharts {
    constructor() {
        this.charts = {};
        this.dataHistory = {
            temperatura: [],
            humedad: [],
            iluminacion: []
        };
        this.initCharts();
        this.startAutoUpdate();
    }

    initCharts() {
        // Configuración común para gráficas
        const chartConfig = {
            type: 'line',
            options: {
                responsive: true,
                maintainAspectRatio: false,
                animation: {
                    duration: 0
                },
                interaction: {
                    intersect: false,
                    mode: 'index',
                },
                scales: {
                    x: {
                        display: true,
                        title: {
                            display: true,
                            text: 'Tiempo'
                        },
                        ticks: {
                            maxTicksLimit: 8
                        }
                    },
                    y: {
                        display: true,
                        title: {
                            display: true,
                            text: 'Valor'
                        }
                    }
                },
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    },
                    tooltip: {
                        enabled: true
                    }
                }
            }
        };

        // Inicializar gráfica de temperatura
        const ctxTemp = document.getElementById('chart-temperatura');
        if (ctxTemp) {
            this.charts.temperatura = new Chart(ctxTemp, {
                ...chartConfig,
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Temperatura (°C)',
                        data: [],
                        borderColor: 'rgb(255, 99, 132)',
                        backgroundColor: 'rgba(255, 99, 132, 0.1)',
                        borderWidth: 3,
                        tension: 0.4,
                        fill: true,
                        pointBackgroundColor: 'rgb(255, 99, 132)',
                        pointBorderColor: '#fff',
                        pointBorderWidth: 2,
                        pointRadius: 4
                    }]
                },
                options: {
                    ...chartConfig.options,
                    scales: {
                        ...chartConfig.options.scales,
                        y: {
                            ...chartConfig.options.scales.y,
                            title: {
                                display: true,
                                text: 'Temperatura (°C)'
                            },
                            suggestedMin: 20,
                            suggestedMax: 45
                        }
                    }
                }
            });
        }

        // Inicializar gráfica de humedad
        const ctxHum = document.getElementById('chart-humedad');
        if (ctxHum) {
            this.charts.humedad = new Chart(ctxHum, {
                ...chartConfig,
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Humedad (%)',
                        data: [],
                        borderColor: 'rgb(54, 162, 235)',
                        backgroundColor: 'rgba(54, 162, 235, 0.1)',
                        borderWidth: 3,
                        tension: 0.4,
                        fill: true,
                        pointBackgroundColor: 'rgb(54, 162, 235)',
                        pointBorderColor: '#fff',
                        pointBorderWidth: 2,
                        pointRadius: 4
                    }]
                },
                options: {
                    ...chartConfig.options,
                    scales: {
                        ...chartConfig.options.scales,
                        y: {
                            ...chartConfig.options.scales.y,
                            title: {
                                display: true,
                                text: 'Humedad (%)'
                            },
                            suggestedMin: 0,
                            suggestedMax: 100
                        }
                    }
                }
            });
        }

        // Inicializar gráfica de iluminación
        const ctxLux = document.getElementById('chart-iluminacion');
        if (ctxLux) {
            this.charts.iluminacion = new Chart(ctxLux, {
                ...chartConfig,
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Iluminación (lux)',
                        data: [],
                        borderColor: 'rgb(255, 205, 86)',
                        backgroundColor: 'rgba(255, 205, 86, 0.1)',
                        borderWidth: 3,
                        tension: 0.4,
                        fill: true,
                        pointBackgroundColor: 'rgb(255, 205, 86)',
                        pointBorderColor: '#fff',
                        pointBorderWidth: 2,
                        pointRadius: 4
                    }]
                },
                options: {
                    ...chartConfig.options,
                    scales: {
                        ...chartConfig.options.scales,
                        y: {
                            ...chartConfig.options.scales.y,
                            title: {
                                display: true,
                                text: 'Iluminación (lux)'
                            },
                            suggestedMin: 0,
                            suggestedMax: 1500
                        }
                    }
                }
            });
        }

        console.log('📊 Gráficas inicializadas correctamente');
    }

    async updateAllData() {
        try {
            const response = await fetch('/api/datos-tiempo-real/');
            if (!response.ok) {
                throw new Error('Error en la respuesta del servidor');
            }
            const datos = await response.json();
            
            this.updateMunicipiosGrid(datos);
            this.updateCharts(datos);
            
        } catch (error) {
            console.error('Error actualizando datos:', error);
            this.showErrorMessage('Error conectando con el servidor');
        }
    }

    updateMunicipiosGrid(datos) {
        const grid = document.getElementById('resumen-municipios');
        if (!grid) return;

        if (!datos || Object.keys(datos).length === 0) {
            grid.innerHTML = `
                <div class="loading-card">
                    <h3>📡 Esperando datos MQTT</h3>
                    <p>Los datos aparecerán aquí cuando se reciban mensajes del broker</p>
                    <small>Asegúrate de que el cliente MQTT esté ejecutándose y recibiendo datos</small>
                </div>
            `;
            return;
        }

        let html = '';
        let municipioCount = 0;
        
        for (const [municipio, datosMunicipio] of Object.entries(datos)) {
            municipioCount++;
            const temp = datosMunicipio.temperatura !== undefined ? datosMunicipio.temperatura : '--';
            const hum = datosMunicipio.humedad !== undefined ? datosMunicipio.humedad : '--';
            const lux = datosMunicipio.iluminacion !== undefined ? datosMunicipio.iluminacion : '--';
            
            html += `
                <div class="card municipio-card">
                    <h3>📍 ${this.capitalizeFirst(municipio)}</h3>
                    <div class="datos-grid">
                        <div class="dato-item">
                            <small>🌡️ Temperatura</small>
                            <div class="valor-dato ${this.getTempColor(temp)}">
                                ${temp !== '--' ? temp + '°C' : '--'}
                            </div>
                        </div>
                        <div class="dato-item">
                            <small>💧 Humedad</small>
                            <div class="valor-dato ${this.getHumColor(hum)}">
                                ${hum !== '--' ? hum + '%' : '--'}
                            </div>
                        </div>
                        <div class="dato-item">
                            <small>💡 Iluminación</small>
                            <div class="valor-dato">
                                ${lux !== '--' ? lux + ' lx' : '--'}
                            </div>
                        </div>
                    </div>
                    <small class="timestamp">Actualizado: ${new Date().toLocaleTimeString('es-MX')}</small>
                </div>
            `;
        }
        
        grid.innerHTML = html;
        
        // Actualizar contador de municipios
        const countElement = document.getElementById('count-municipios');
        if (countElement) {
            countElement.textContent = municipioCount;
        }
        
        console.log(`🏙️ Mostrando ${municipioCount} municipios`);
    }

    updateCharts(datos) {
        const now = new Date().toLocaleTimeString('es-MX', { 
            hour: '2-digit', 
            minute: '2-digit',
            second: '2-digit'
        });
        
        // Procesar datos para las gráficas
        let hasNewData = false;
        
        Object.entries(datos).forEach(([municipio, datosMunicipio]) => {
            Object.entries(datosMunicipio).forEach(([tipoDato, valor]) => {
                if (valor !== undefined && this.dataHistory[tipoDato]) {
                    hasNewData = true;
                    
                    // Limitar a 12 puntos de datos
                    if (this.dataHistory[tipoDato].length >= 12) {
                        this.dataHistory[tipoDato].shift();
                    }
                    
                    this.dataHistory[tipoDato].push({
                        time: now,
                        value: valor,
                        municipio: municipio
                    });
                }
            });
        });

        // Solo actualizar gráficas si hay nuevos datos
        if (hasNewData) {
            this.updateChartData('temperatura');
            this.updateChartData('humedad');
            this.updateChartData('iluminacion');
        }
    }

    updateChartData(tipoDato) {
        const chart = this.charts[tipoDato];
        if (!chart || !this.dataHistory[tipoDato].length) return;

        const labels = this.dataHistory[tipoDato].map(item => item.time);
        const data = this.dataHistory[tipoDato].map(item => item.value);

        chart.data.labels = labels;
        chart.data.datasets[0].data = data;
        chart.update('none');
    }

    capitalizeFirst(string) {
        return string.charAt(0).toUpperCase() + string.slice(1);
    }

    getTempColor(temp) {
        if (temp === '--') return '';
        if (temp > 35) return 'high-temp';
        if (temp < 20) return 'low-temp';
        return 'normal-temp';
    }

    getHumColor(hum) {
        if (hum === '--') return '';
        if (hum > 70) return 'high-hum';
        if (hum < 30) return 'low-hum';
        return 'normal-hum';
    }

    showErrorMessage(message) {
        const grid = document.getElementById('resumen-municipios');
        if (grid) {
            grid.innerHTML = `
                <div class="error-card">
                    <h3>❌ Error</h3>
                    <p>${message}</p>
                </div>
            `;
        }
    }

    startAutoUpdate() {
        // Actualizar cada 3 segundos
        setInterval(() => {
            this.updateAllData();
        }, 3000);
        
        // Primera carga inmediata
        setTimeout(() => {
            this.updateAllData();
        }, 500);
        
        console.log('🔄 Sistema de actualización automática iniciado');
    }
}

// Inicializar dashboard cuando se carga la página
document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 Inicializando Dashboard IoT...');
    window.dashboardCharts = new DashboardCharts();
});