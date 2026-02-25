// Navbar Scroll Effect
const navbar = document.getElementById('navbar');
window.addEventListener('scroll', () => {
    if (window.scrollY > 50) {
        navbar.classList.add('scrolled');
    } else {
        navbar.classList.remove('scrolled');
    }
});

// Mobile Menu Toggle
const hamburger = document.querySelector('.hamburger');
const navLinks = document.querySelector('.nav-links');
const navItems = document.querySelectorAll('.nav-link');

hamburger.addEventListener('click', () => {
    hamburger.classList.toggle('active');
    navLinks.classList.toggle('active');
});

// Close mobile menu when clicking a link
navItems.forEach(item => {
    item.addEventListener('click', () => {
        hamburger.classList.remove('active');
        navLinks.classList.remove('active');
    });
});

// Intersection Observer for Scroll Animations
const observerOptions = {
    root: null,
    rootMargin: '0px',
    threshold: 0.15 // Trigger when 15% visible
};

const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.classList.add('visible');
            // Optional: unobserve after animating once
            // observer.unobserve(entry.target); 
        }
    });
}, observerOptions);

// Select elements to animate
const animatedElements = document.querySelectorAll('.animate-up, .fade-in, .fade-up');
animatedElements.forEach(el => observer.observe(el));

// Trigger initial hero animations after short delay
window.addEventListener('load', () => {
    setTimeout(() => {
        document.querySelectorAll('.hero .animate-up').forEach(el => {
            el.classList.add('visible');
        });
    }, 100);
});

// Menu Filtering Logic
const filterBtns = document.querySelectorAll('.filter-btn');
const menuCards = document.querySelectorAll('.menu-card');

filterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        // Remove active class from all buttons
        filterBtns.forEach(b => b.classList.remove('active'));
        // Add active class to clicked button
        btn.classList.add('active');

        const filterValue = btn.getAttribute('data-filter');

        menuCards.forEach(card => {
            // Add fade out animation logic
            card.style.opacity = '0';
            card.style.transform = 'scale(0.95)';

            setTimeout(() => {
                const category = card.getAttribute('data-category');

                if (filterValue === 'all' || filterValue === category) {
                    card.style.display = 'block';
                    // Trigger reflow to restart animation
                    void card.offsetWidth;
                    card.style.opacity = '1';
                    card.style.transform = 'scale(1)';
                } else {
                    card.style.display = 'none';
                }
            }, 300); // Wait for fade out transition
        });
    });
});

// Add to Cart Interaction (Micro-animation demonstration)
const addBtns = document.querySelectorAll('.add-btn');

addBtns.forEach(btn => {
    btn.addEventListener('click', function (e) {
        // Simple visual feedback
        const originalText = this.innerHTML;
        this.innerHTML = '✓';
        this.style.background = 'var(--success)';
        this.style.transform = 'scale(1.1)';

        // Redirection with URL parameter
        const itemName = this.closest('.card-content').querySelector('h3').innerText;
        setTimeout(() => {
            window.location.href = `order.html?item=${encodeURIComponent(itemName)}`;
        }, 400);
    });
});

// Smooth scroll for anchor links
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const targetId = this.getAttribute('href');
        if (targetId === '#') return;

        const targetElement = document.querySelector(targetId);
        if (targetElement) {
            targetElement.scrollIntoView({
                behavior: 'smooth'
            });
        }
    });
});
