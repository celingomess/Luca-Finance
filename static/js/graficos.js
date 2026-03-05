// Configuração Global Otimizada
Chart.defaults.color = '#64748b';
Chart.defaults.font.family = 'Inter';

function renderizarDashboard(dadosRosca, dadosLinha) {
    
    // Gráfico Rosca (Desligamos animação de rotação pesada)
    const ctxRosca = document.getElementById('graficoRosca');
    if (ctxRosca && dadosRosca.valores.length > 0) {
        new Chart(ctxRosca, {
            type: 'doughnut',
            data: {
                labels: dadosRosca.labels,
                datasets: [{
                    data: dadosRosca.valores,
                    backgroundColor: dadosRosca.cores,
                    borderWidth: 0,
                    hoverOffset: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '80%',
                animation: { duration: 800 }, // Animação mais rápida
                plugins: { legend: { display: false } }
            }
        });
    }

    // Gráfico Linha (Simplificado o Gradiente)
    const ctxLinha = document.getElementById('graficoLinha');
    if (ctxLinha && dadosLinha.valores.length > 0) {
        
        // Gradiente simples
        let gradient = ctxLinha.getContext('2d').createLinearGradient(0, 0, 0, 300);
        gradient.addColorStop(0, 'rgba(99, 102, 241, 0.4)');
        gradient.addColorStop(1, 'rgba(99, 102, 241, 0.0)');

        new Chart(ctxLinha, {
            type: 'line',
            data: {
                labels: dadosLinha.labels,
                datasets: [{
                    label: 'Gastos',
                    data: dadosLinha.valores,
                    borderColor: '#6366f1',
                    backgroundColor: gradient,
                    borderWidth: 2, // Linha mais fina renderiza mais rápido
                    pointRadius: 0, // Remove bolinhas (muito mais leve)
                    pointHitRadius: 10, // Mantém área de clique
                    fill: true,
                    tension: 0.3
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                animation: { duration: 800 },
                plugins: { legend: { display: false } },
                scales: {
                    y: { display: false }, // Esconde eixo Y para limpar visual
                    x: { display: false }  // Esconde eixo X
                }
            }
        });
    }
}