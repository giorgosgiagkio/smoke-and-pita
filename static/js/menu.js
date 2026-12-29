
document.addEventListener('DOMContentLoaded', function () {

    // ===================================
    // 1. CART COUNT UPDATE
    // ===================================

    function updateCartCount(count) {

        const cartCount = document.querySelector('.cart-count');

        if (cartCount && count !== undefined) {
            cartCount.textContent = count;
        }

    }


    // ===================================
    // 2. ADD TO CART - AJAX
    // ===================================

    async function handleCartForm(form, button, successText) {

        if (!button) return;

        const originalText = button.textContent;

        button.disabled = true;
        button.textContent = 'Adding...';

        try {

            const response = await fetch(form.action, {

                method: 'POST',

                body: new FormData(form),

                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }

            });

            const contentType = response.headers.get('content-type');

            if (!contentType || !contentType.includes('application/json')) {
                throw new Error('The server did not return a valid JSON response.');
            }

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(data.message || 'Something went wrong.');
            }

            updateCartCount(data.cart_count);

            let message = form.querySelector('.cart-message');

            if (!message) {

                message = document.createElement('p');
                message.classList.add('cart-message');

                form.appendChild(message);

            }

            message.textContent = successText || '✓ Added to cart!';

            button.textContent = 'Added!';

            const quantityInput = form.querySelector('input[name="quantity"]');

            if (quantityInput) {
                quantityInput.value = 1;
            }

            setTimeout(() => {

                button.textContent = originalText;
                button.disabled = false;

            }, 1500);

        } catch (error) {

            console.error('Add to cart error:', error);

            button.textContent = 'Error';

            setTimeout(() => {

                button.textContent = originalText;
                button.disabled = false;

            }, 2000);

        }

    }


    // ===================================
    // 3. LOAD PRODUCTS FROM REST API
    // ===================================

    const menuConfig = document.getElementById('menu-config');
    const productGrid = document.getElementById('product-grid');

    if (menuConfig && productGrid) {

        const apiUrl = menuConfig.dataset.apiUrl;
        const addUrlTemplate = menuConfig.dataset.addUrlTemplate;

        const csrfToken = document.querySelector(
            '#csrf-token-form [name="csrfmiddlewaretoken"]'
        )?.value;

        async function loadProducts() {

            productGrid.innerHTML = `
                <p class="empty-menu">
                    ${menuConfig.dataset.loading}
                </p>
            `;

            try {

                const response = await fetch(apiUrl, {

                    method: 'GET',

                    headers: {
                        'Accept': 'application/json'
                    }

                });

                if (!response.ok) {
                    throw new Error('API request failed.');
                }

                const data = await response.json();

                // Support normal and paginated DRF responses.
                const products = Array.isArray(data) ? data : data.results;

                if (!Array.isArray(products)) {
                    throw new Error('Invalid API response.');
                }

                productGrid.innerHTML = '';

                if (products.length === 0) {

                    productGrid.innerHTML = `
                        <p class="empty-menu">
                            ${menuConfig.dataset.empty}
                        </p>
                    `;

                    return;
                }

                products.forEach(product => {

                    // Create product card
                    const card = document.createElement('div');

                    card.className = 'product-card';
                    card.dataset.category = product.category;


                    // Product image
                    if (product.image) {

                        const image = document.createElement('img');

                        image.src = product.image;
                        image.alt = product.name;
                        image.loading = 'lazy';

                        card.appendChild(image);

                    }


                    // Product information
                    const info = document.createElement('div');

                    info.className = 'product-info';


                    // Product name
                    const name = document.createElement('h3');

                    name.textContent = product.name;


                    // Product description
                    const description = document.createElement('p');

                    description.textContent = product.description;


                    // Product price
                    const priceContainer = document.createElement('div');

                    priceContainer.className = 'menu-product-price';


                    // Check if product has a valid offer
                    const hasOffer =
                        product.is_on_offer &&
                        product.offer_price !== null &&
                        product.offer_price !== '' &&
                        Number(product.offer_price) > 0 &&
                        Number(product.offer_price) < Number(product.price);


                    if (hasOffer) {

                        const oldPrice = document.createElement('span');

                        oldPrice.className = 'old-price';

                        oldPrice.textContent =
                            `€${Number(product.price).toFixed(2)}`;


                        const newPrice = document.createElement('span');

                        newPrice.className = 'new-price';

                        newPrice.textContent =
                            `€${Number(product.offer_price).toFixed(2)}`;


                        const offerBadge = document.createElement('span');

                        offerBadge.className = 'offer-badge';

                        offerBadge.textContent = menuConfig.dataset.offer;


                        priceContainer.append(
                            oldPrice,
                            newPrice,
                            offerBadge
                        );

                    } else {

                        const regularPrice = document.createElement('span');

                        regularPrice.className = 'regular-price';

                        regularPrice.textContent =
                            `€${Number(product.price).toFixed(2)}`;

                        priceContainer.appendChild(regularPrice);

                    }


                    // Add to cart form
                    const form = document.createElement('form');

                    form.method = 'POST';

                    form.action = addUrlTemplate.replace(
                        /0\/$/,
                        `${product.id}/`
                    );

                    form.className = 'card-cart-form';


                    // CSRF token
                    const csrfInput = document.createElement('input');

                    csrfInput.type = 'hidden';
                    csrfInput.name = 'csrfmiddlewaretoken';
                    csrfInput.value = csrfToken || '';


                    // Cart controls
                    const controls = document.createElement('div');

                    controls.className = 'card-cart-controls';


                    // Quantity
                    const quantityContainer = document.createElement('div');

                    quantityContainer.className = 'card-quantity';


                    const label = document.createElement('label');

                    label.textContent = menuConfig.dataset.qty;
                    label.htmlFor = `quantity-${product.id}`;


                    const quantity = document.createElement('input');

                    quantity.type = 'number';
                    quantity.id = `quantity-${product.id}`;
                    quantity.name = 'quantity';
                    quantity.value = 1;
                    quantity.min = 1;
                    quantity.required = true;


                    quantityContainer.append(label, quantity);


                    // Add button
                    const button = document.createElement('button');

                    button.type = 'submit';
                    button.className = 'quick-add-btn';
                    button.textContent = menuConfig.dataset.add;


                    controls.append(
                        quantityContainer,
                        button
                    );


                    // Success message
                    const message = document.createElement('div');

                    message.className = 'cart-message';

                    message.setAttribute('aria-live', 'polite');


                    form.append(
                        csrfInput,
                        controls,
                        message
                    );


                    // Complete product card
                    info.append(
                        name,
                        description,
                        priceContainer,
                        form
                    );

                    card.appendChild(info);

                    productGrid.appendChild(card);

                });

            } catch (error) {

                console.error('Error loading products:', error);

                productGrid.innerHTML = `
                    <p class="empty-menu">
                        ${menuConfig.dataset.error}
                    </p>
                `;

            }

        }


        // ===================================
        // LIVE PRODUCT SEARCH
        // ===================================

        const searchInput = document.getElementById('product-search');

        if (searchInput) {

            searchInput.addEventListener('input', function () {

                const searchValue = this.value
                    .trim()
                    .toLowerCase();

                const productCards = productGrid.querySelectorAll('.product-card');

                let visibleProducts = 0;

                productCards.forEach(card => {

                    const productName = card.querySelector('h3')?.textContent.toLowerCase() || '';

                    const productDescription = card.querySelector('.product-info p')?.textContent.toLowerCase() || '';

                    const matchesSearch =
                        productName.includes(searchValue) ||
                        productDescription.includes(searchValue);

                    card.style.display = matchesSearch ? '' : 'none';

                    if (matchesSearch) {
                        visibleProducts++;
                    }

                });

                // Show message when there are no results
                let noResults = productGrid.querySelector('.no-search-results');

                if (visibleProducts === 0 && productCards.length > 0) {

                    if (!noResults) {

                        noResults = document.createElement('p');

                        noResults.className = 'empty-menu no-search-results';

                        noResults.textContent = 'No products found.';

                        productGrid.appendChild(noResults);

                    }

                } else if (noResults) {

                    noResults.remove();

                }

            });

        }

        // Load products when Menu opens
        loadProducts();


        // ===================================
        // 4. CATEGORY FILTERS
        // ===================================

        const categoryButtons = document.querySelectorAll('.category-btn');

        categoryButtons.forEach(button => {

            button.addEventListener('click', function () {

                const selectedCategory = this.dataset.category;

                // Query cards AFTER they have been loaded from API
                const productCards = productGrid.querySelectorAll('.product-card');

                productCards.forEach(card => {

                    const productCategory = card.dataset.category;

                    if (
                        selectedCategory === 'all' ||
                        productCategory === selectedCategory
                    ) {

                        card.style.display = '';

                    } else {

                        card.style.display = 'none';

                    }

                });


                categoryButtons.forEach(btn => {
                    btn.classList.remove('active');
                });

                this.classList.add('active');

            });

        });


        // ===================================
        // 5. PRODUCT CARD CART FORMS
        // ===================================

        // Event delegation: works for cards created dynamically by API.

        productGrid.addEventListener('submit', function (event) {

            const form = event.target.closest('.card-cart-form');

            if (!form) return;

            event.preventDefault();

            const button = form.querySelector('.quick-add-btn');

            handleCartForm(
                form,
                button,
                '✓ Added to cart!'
            );

        });

    }


    // ===================================
    // 6. OFFERS CART FORMS
    // ===================================

    const offerForms = document.querySelectorAll('.offer-cart-form');

    offerForms.forEach(form => {

        form.addEventListener('submit', function (event) {

            event.preventDefault();

            const button = form.querySelector('.offer-add-btn');

            handleCartForm(
                form,
                button,
                '✓ Offer added to cart!'
            );

        });

    });


    // ===================================
    // 7. HERO IMAGE SLIDER
    // ===================================

    const slides = document.querySelectorAll('.hero-slide');

    const currentSlideText = document.getElementById('current-slide');
    const totalSlidesText = document.getElementById('total-slides');

    if (slides.length > 0) {

        let currentSlide = 0;

        // Set total number of slides
        if (totalSlidesText) {

            totalSlidesText.textContent =
                String(slides.length).padStart(2, '0');

        }


        // First slide active initially
        slides.forEach((slide, index) => {

            slide.classList.toggle('active', index === 0);

        });


        if (currentSlideText) {
            currentSlideText.textContent = '01';
        }


        // Change image every 3 seconds
        if (slides.length > 1) {

            setInterval(function () {

                slides[currentSlide].classList.remove('active');

                currentSlide = (currentSlide + 1) % slides.length;

                slides[currentSlide].classList.add('active');

                if (currentSlideText) {

                    currentSlideText.textContent =
                        String(currentSlide + 1).padStart(2, '0');

                }

            }, 3000);

        }

    }

});
