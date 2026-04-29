function toggleMenu() {
    document.querySelector('.nav-links').classList.toggle('open');
}

// Auto-dismiss flash messages after 4 seconds
document.addEventListener('DOMContentLoaded', () => {
    const flashes = document.querySelectorAll('.flash');
    flashes.forEach(flash => {
        setTimeout(() => {
            flash.style.opacity = '0';
            flash.style.transform = 'translateY(-8px)';
            flash.style.transition = 'all .3s ease';
            setTimeout(() => flash.remove(), 300);
        }, 4000);
    });
});
