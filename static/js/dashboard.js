
document.addEventListener('DOMContentLoaded', function () {

    if (typeof Chart === 'undefined') {
        console.error('Chart.js could not be loaded.');
        return;
    }


    // ===================================
    // CHART DEFAULTS
    // ===================================

    Chart.defaults.color = '#BDBDBD';

    Chart.defaults.font.family =
        'Arial, Helvetica, sans-serif';


    // ===================================
    // READ DJANGO JSON DATA
    // ===================================

    function readData(id) {

        const element = document.getElementById(id);

        if (!element) {
            return [];
        }

        try {

            return JSON.parse(element.textContent);

        } catch (error) {

            console.error(
                `Could not read chart data: ${id}`,
                error
            );

            return [];

        }

    }


    const dailyLabels = readData('daily-labels');
    const dailyValues = readData('daily-values');

    const monthlyLabels = readData('monthly-labels');
    const monthlyValues = readData('monthly-values');

    const statusLabels = readData('status-labels');
    const statusValues = readData('status-values');

    const weekdayLabels = readData('weekday-labels');
    const weekdayValues = readData('weekday-values');

    const hourlyLabels = readData('hourly-labels');
    const hourlyValues = readData('hourly-values');


    // ===================================
    // SHARED BAR CHART OPTIONS
    // ===================================

    function barChartOptions() {

        return {

            responsive: true,

            maintainAspectRatio: false,

            plugins: {

                legend: {
                    display: false
                },

                tooltip: {
                    backgroundColor: '#1c1c1c',
                    titleColor: '#D6AD55',
                    bodyColor: '#ffffff',
                    padding: 12,
                    borderColor: '#444444',
                    borderWidth: 1
                }

            },

            scales: {

                x: {

                    grid: {
                        display: false
                    },

                    ticks: {
                        color: '#BDBDBD'
                    }

                },

                y: {

                    beginAtZero: true,

                    grid: {
                        color: '#444444'
                    },

                    ticks: {
                        color: '#BDBDBD',
                        precision: 0
                    }

                }

            }

        };

    }


    // ===================================
    // HIGHLIGHT BUSIEST PERIOD
    // ===================================

    function highlightMaximum(values) {

        const maximum = Math.max(...values);

        return values.map(value => {

            return value === maximum && value > 0
                ? '#D6AD55'
                : '#82704C';

        });

    }


    // ===================================
    // DAILY RESERVATIONS CHART
    // ===================================

    const dailyCanvas = document.getElementById(
        'dailyReservationsChart'
    );

    if (dailyCanvas) {

        new Chart(dailyCanvas, {

            type: 'bar',

            data: {

                labels: dailyLabels,

                datasets: [{

                    label: 'Reservations',

                    data: dailyValues,

                    backgroundColor: '#D6AD55',

                    hoverBackgroundColor: '#F0CA76',

                    borderRadius: 6,

                    maxBarThickness: 55

                }]

            },

            options: barChartOptions()

        });

    }


    // ===================================
    // MONTHLY RESERVATIONS CHART
    // ===================================

    const monthlyCanvas = document.getElementById(
        'monthlyReservationsChart'
    );

    if (monthlyCanvas) {

        new Chart(monthlyCanvas, {

            type: 'bar',

            data: {

                labels: monthlyLabels,

                datasets: [{

                    label: 'Reservations',

                    data: monthlyValues,

                    backgroundColor:
                        highlightMaximum(monthlyValues),

                    hoverBackgroundColor: '#F0CA76',

                    borderRadius: 6,

                    maxBarThickness: 45

                }]

            },

            options: barChartOptions()

        });

    }


    // ===================================
    // RESERVATION STATUS COLORS
    // ===================================

    const statusColorMap = {

        'Pending': '#D6AD55',

        'Confirmed': '#81C784',

        'Completed': '#90CAF9',

        'Cancelled': '#EF9A9A',

        'No Show': '#E6A15C'

    };

    const statusColors = statusLabels.map(label => {

        return statusColorMap[label] || '#BDBDBD';

    });


    // ===================================
    // RESERVATION STATUS CHART
    // ===================================

    const statusCanvas = document.getElementById(
        'reservationStatusChart'
    );

    if (statusCanvas) {

        if (statusValues.every(value => value === 0)) {

            const message = document.createElement('p');

            message.className = 'dashboard-empty-state';

            message.textContent =
                'No reservation data available.';

            statusCanvas.replaceWith(message);

        } else {

            new Chart(statusCanvas, {

                type: 'doughnut',

                data: {

                    labels: statusLabels,

                    datasets: [{

                        data: statusValues,

                        backgroundColor: statusColors,

                        borderColor: '#303030',

                        borderWidth: 4,

                        hoverOffset: 8

                    }]

                },

                options: {

                    responsive: true,

                    maintainAspectRatio: false,

                    cutout: '72%',

                    plugins: {

                        legend: {

                            position: 'bottom',

                            labels: {

                                color: '#BDBDBD',

                                padding: 20,

                                usePointStyle: true

                            }

                        },

                        tooltip: {

                            backgroundColor: '#1c1c1c',

                            titleColor: '#D6AD55',

                            bodyColor: '#ffffff',

                            padding: 12,

                            borderColor: '#444444',

                            borderWidth: 1,

                            callbacks: {

                                label: function (context) {

                                    const total =
                                        context.dataset.data.reduce(
                                            (sum, value) => sum + value,
                                            0
                                        );

                                    const value = context.raw;

                                    const percentage = total > 0
                                        ? (value / total * 100).toFixed(1)
                                        : '0.0';

                                    return `${context.label}: ${value} (${percentage}%)`;

                                }

                            }

                        }

                    }

                }

            });

        }

    }


    // ===================================
    // WEEKDAY RESERVATIONS CHART
    // ===================================

    const weekdayCanvas = document.getElementById(
        'weekdayReservationsChart'
    );

    if (weekdayCanvas) {

        const weekdayOptions = barChartOptions();

        weekdayOptions.indexAxis = 'y';

        weekdayOptions.scales = {

            x: {

                beginAtZero: true,

                grid: {
                    color: '#444444'
                },

                ticks: {
                    color: '#BDBDBD',
                    precision: 0
                }

            },

            y: {

                grid: {
                    display: false
                },

                ticks: {
                    color: '#BDBDBD'
                }

            }

        };

        new Chart(weekdayCanvas, {

            type: 'bar',

            data: {

                labels: weekdayLabels,

                datasets: [{

                    label: 'Reservations',

                    data: weekdayValues,

                    backgroundColor:
                        highlightMaximum(weekdayValues),

                    hoverBackgroundColor: '#F0CA76',

                    borderRadius: 5,

                    maxBarThickness: 30

                }]

            },

            options: weekdayOptions

        });

    }


    // ===================================
    // HOURLY RESERVATIONS CHART
    // ===================================

    const hourlyCanvas = document.getElementById(
        'hourlyReservationsChart'
    );

    if (hourlyCanvas) {

        new Chart(hourlyCanvas, {

            type: 'bar',

            data: {

                labels: hourlyLabels,

                datasets: [{

                    label: 'Reservations',

                    data: hourlyValues,

                    backgroundColor:
                        highlightMaximum(hourlyValues),

                    hoverBackgroundColor: '#F0CA76',

                    borderRadius: 5,

                    maxBarThickness: 35

                }]

            },

            options: barChartOptions()

        });

    }

});
