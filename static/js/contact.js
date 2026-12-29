
document.addEventListener('DOMContentLoaded', function () {

    const contactForm = document.getElementById('contact-form');

    if (!contactForm) return;

    const submitButton = document.getElementById('contact-submit-btn');
    const feedback = document.getElementById('contact-feedback');

    const originalButtonText = submitButton.textContent.trim();


    // ===================================
    // CONTACT FORM SUBMISSION
    // ===================================

    contactForm.addEventListener('submit', async function (event) {

        event.preventDefault();

        if (submitButton.disabled) return;


        // Reset feedback

        feedback.textContent = '';
        feedback.className = '';


        // Disable button during submission

        submitButton.disabled = true;
        submitButton.textContent = 'SENDING...';


        // Get CSRF token

        const csrfToken = contactForm.querySelector(
            '[name=csrfmiddlewaretoken]'
        ).value;


        // Collect form data

        const formData = {
            full_name: contactForm.elements.full_name.value.trim(),
            email: contactForm.elements.email.value.trim(),
            subject: contactForm.elements.subject.value.trim(),
            message: contactForm.elements.message.value.trim()
        };


        try {

            const response = await fetch(contactForm.dataset.apiUrl, {

                method: 'POST',

                headers: {
                    'Content-Type': 'application/json',
                    'Accept': 'application/json',
                    'X-CSRFToken': csrfToken
                },

                body: JSON.stringify(formData)

            });


            // Successful submission

            if (response.status === 201) {

                feedback.className = 'success';

                feedback.textContent =
                    '✓ Thank you for contacting SMOKE & PITA! ' +
                    'Your message has been received successfully.';

                contactForm.reset();

            } else {

                // Handle API validation errors

                const data = await response.json().catch(() => ({}));

                const errors = Object.values(data)
                    .flat()
                    .filter(value => typeof value === 'string');

                feedback.className = 'error';

                feedback.textContent = errors.length
                    ? errors.join(' ')
                    : 'Something went wrong. Please try again.';

            }

        } catch (error) {

            console.error('Contact form error:', error);

            feedback.className = 'error';

            feedback.textContent =
                'Unable to connect to the server. Please try again.';

        } finally {

            submitButton.disabled = false;
            submitButton.textContent = originalButtonText;

        }

    });

});
