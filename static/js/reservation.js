
document.addEventListener('DOMContentLoaded', function () {

    const form = document.getElementById('reservation-form');

    if (!form) return;

    const dateInput = document.getElementById('reservation-date');
    const guestsInput = document.getElementById('reservation-guests');
    const timeSlots = document.getElementById('time-slots');
    const selectedStartTime = document.getElementById('selected-start-time');
    const submitButton = document.getElementById('reservation-submit-btn');
    const feedback = document.getElementById('reservation-feedback');

    const originalButtonText = submitButton.textContent.trim();

    let availabilityController = null;
    let isSubmitting = false;


    // ===================================
    // DISPLAY FEEDBACK
    // ===================================

    function showFeedback(message, type) {

        feedback.textContent = message;
        feedback.className = type;

    }


    function clearFeedback() {

        feedback.textContent = '';
        feedback.className = '';

    }


    // ===================================
    // DISPLAY SLOT MESSAGE
    // ===================================

    function showSlotMessage(message) {

        timeSlots.replaceChildren();

        const paragraph = document.createElement('p');

        paragraph.className = 'slots-placeholder';
        paragraph.textContent = message;

        timeSlots.appendChild(paragraph);

    }


    // ===================================
    // LOAD AVAILABLE TIME SLOTS
    // ===================================

    async function loadAvailability() {

        if (availabilityController) {
            availabilityController.abort();
        }

        availabilityController = new AbortController();

        const controller = availabilityController;

        selectedStartTime.value = '';
        submitButton.disabled = true;

        const date = dateInput.value;
        const guests = guestsInput.value;

        if (!date || !guests) {

            showSlotMessage(
                'Select a date and number of guests.'
            );

            return;

        }

        showSlotMessage('Checking availability...');

        const params = new URLSearchParams({
            date: date,
            guests: guests
        });

        try {

            const response = await fetch(
                `${form.dataset.availabilityUrl}?${params}`,
                {
                    method: 'GET',

                    headers: {
                        'Accept': 'application/json'
                    },

                    signal: controller.signal
                }
            );

            const data = await response.json();

            if (controller.signal.aborted) return;

            if (!response.ok) {

                throw new Error(
                    Array.isArray(data.detail)
                        ? data.detail.join(' ')
                        : data.detail || 'Unable to load availability.'
                );

            }

            renderTimeSlots(data.slots);

        } catch (error) {

            if (
                error.name === 'AbortError' ||
                controller.signal.aborted
            ) return;

            showSlotMessage(
                error.message || 'Unable to load available times.'
            );

        }

    }


    // ===================================
    // RENDER TIME SLOT BUTTONS
    // ===================================

    function renderTimeSlots(slots) {

        timeSlots.replaceChildren();

        if (!slots || slots.length === 0) {

            showSlotMessage(
                'No remaining time slots for this date.'
            );

            return;

        }

        slots.forEach(slot => {

            const button = document.createElement('button');

            button.type = 'button';
            button.className = 'time-slot-btn';
            button.textContent = slot.time;
            button.disabled = !slot.available;

            button.setAttribute('aria-pressed', 'false');

            if (!slot.available) {

                button.title = 'Unavailable';

            }

            button.addEventListener('click', function () {

                if (isSubmitting) return;

                timeSlots.querySelectorAll('.time-slot-btn')
                    .forEach(btn => {

                        btn.classList.remove('selected');

                        btn.setAttribute(
                            'aria-pressed',
                            'false'
                        );

                    });

                button.classList.add('selected');

                button.setAttribute(
                    'aria-pressed',
                    'true'
                );

                selectedStartTime.value = slot.start_time;

                submitButton.disabled = false;

                clearFeedback();

            });

            timeSlots.appendChild(button);

        });

        if (!slots.some(slot => slot.available)) {

            const message = document.createElement('p');

            message.className = 'slots-placeholder';

            message.textContent =
                'No available tables. Please select another date.';

            timeSlots.appendChild(message);

        }

    }


    // ===================================
    // DATE AND GUEST CHANGES
    // ===================================

    dateInput.addEventListener('change', function () {

        clearFeedback();
        loadAvailability();

    });

    guestsInput.addEventListener('change', function () {

        clearFeedback();
        loadAvailability();

    });


    // ===================================
    // CREATE RESERVATION
    // ===================================

    form.addEventListener('submit', async function (event) {

        event.preventDefault();

        if (isSubmitting) return;

        clearFeedback();

        if (!selectedStartTime.value) {

            showFeedback(
                'Please select an available time.',
                'error'
            );

            return;

        }

        const csrfToken = form.querySelector(
            '[name=csrfmiddlewaretoken]'
        ).value;

        const reservationData = {

            full_name: form.elements.full_name.value.trim(),

            email: form.elements.email.value.trim(),

            phone: form.elements.phone.value.trim(),

            start_time: selectedStartTime.value,

            number_of_guests: Number(guestsInput.value),

            special_requests:
                form.elements.special_requests.value.trim()

        };

        isSubmitting = true;

        submitButton.disabled = true;
        submitButton.textContent = 'BOOKING...';

        dateInput.disabled = true;
        guestsInput.disabled = true;

        try {

            const response = await fetch(
                form.dataset.createUrl,
                {

                    method: 'POST',

                    headers: {
                        'Content-Type': 'application/json',
                        'Accept': 'application/json',
                        'X-CSRFToken': csrfToken
                    },

                    body: JSON.stringify(reservationData)

                }
            );

            const data = await response.json().catch(() => ({}));

            if (response.status === 201) {

                showFeedback(
                    `✓ Reservation #${data.id} received successfully! ` +
                    'Your reservation is pending confirmation.',
                    'success'
                );

                form.elements.special_requests.value = '';

            } else {

                const errors = Object.values(data)
                    .flat()
                    .filter(value => typeof value === 'string');

                showFeedback(
                    errors.length
                        ? errors.join(' ')
                        : 'Unable to create reservation. Please try again.',
                    'error'
                );

            }

        } catch (error) {

            console.error('Reservation error:', error);

            showFeedback(
                'Unable to verify the reservation result. ' +
                'Please contact us before trying again.',
                'error'
            );

        } finally {

            isSubmitting = false;

            dateInput.disabled = false;
            guestsInput.disabled = false;

            submitButton.textContent = originalButtonText;

            await loadAvailability();

        }

    });


    // ===================================
    // INITIAL AVAILABILITY LOAD
    // ===================================

    loadAvailability();

});
