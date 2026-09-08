document.addEventListener("DOMContentLoaded", () => {
    
    // Custom Cursor Glow
    const cursor = document.querySelector(".cursor-glow");
    let mouseX = window.innerWidth / 2;
    let mouseY = window.innerHeight / 2;
    
    document.addEventListener("mousemove", (e) => {
        mouseX = e.clientX;
        mouseY = e.clientY;
        cursor.style.left = `${mouseX}px`;
        cursor.style.top = `${mouseY}px`;
    });

    // Three.js Setup
    const container = document.getElementById("canvas-3d-container");
    const scene = new THREE.Scene();
    
    // Camera
    const camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
    camera.position.z = 300;
    
    // Renderer
    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: false });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.appendChild(renderer.domElement);

    // Particles Configuration
    const particleCount = 6000;
    const geometry = new THREE.BufferGeometry();
    const positions = new Float32Array(particleCount * 3);
    const colors = new Float32Array(particleCount * 3);
    const sizes = new Float32Array(particleCount);
    const initialPositions = new Float32Array(particleCount * 3);

    // Color definitions for transitions
    const colorThemes = {
        hero: [new THREE.Color("#4f46e5"), new THREE.Color("#06b6d4")],
        features: [new THREE.Color("#9333ea"), new THREE.Color("#ec4899")],
        howItWorks: [new THREE.Color("#06b6d4"), new THREE.Color("#10b981")],
        stats: [new THREE.Color("#fbbf24"), new THREE.Color("#f97316")],
        cta: [new THREE.Color("#4f46e5"), new THREE.Color("#ec4899"), new THREE.Color("#10b981")]
    };

    let currentColorTheme = colorThemes.hero;

    // Initialize Particles
    for (let i = 0; i < particleCount; i++) {
        // Galaxy-like distribution
        const radius = Math.random() * 400;
        const theta = Math.random() * Math.PI * 2;
        const phi = (Math.random() - 0.5) * Math.PI;

        const x = radius * Math.cos(theta) * Math.cos(phi);
        const y = radius * Math.sin(phi);
        const z = radius * Math.sin(theta) * Math.cos(phi);

        positions[i * 3] = x;
        positions[i * 3 + 1] = y;
        positions[i * 3 + 2] = z;
        
        initialPositions[i * 3] = x;
        initialPositions[i * 3 + 1] = y;
        initialPositions[i * 3 + 2] = z;

        // Initialize with hero colors
        const color = Math.random() > 0.5 ? colorThemes.hero[0] : colorThemes.hero[1];
        colors[i * 3] = color.r;
        colors[i * 3 + 1] = color.g;
        colors[i * 3 + 2] = color.b;

        sizes[i] = Math.random() * 2;
    }

    geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    geometry.setAttribute('size', new THREE.BufferAttribute(sizes, 1));

    // Custom Shader Material for particles
    const material = new THREE.PointsMaterial({
        size: 2,
        vertexColors: true,
        blending: THREE.AdditiveBlending,
        transparent: true,
        opacity: 0.8,
        sizeAttenuation: true
    });

    const particles = new THREE.Points(geometry, material);
    scene.add(particles);

    // Scroll & Section tracking
    let scrollProgress = 0;
    let currentSectionIndex = 0;
    
    // Animation Targets based on scroll
    const cameraTargets = [
        { z: 300, y: 0, rotX: 0, rotY: 0 },         // Hero
        { z: 200, y: 50, rotX: 0.2, rotY: 0.5 },    // Features
        { z: 400, y: -50, rotX: -0.2, rotY: -0.5 }, // How it works
        { z: 100, y: 0, rotX: 0.5, rotY: 1.0 },     // Stats
        { z: 350, y: 100, rotX: -0.3, rotY: 0 }     // CTA
    ];

    let currentCamTarget = cameraTargets[0];
    let time = 0;

    // Scroll Observer
    const sections = document.querySelectorAll('.section');
    const observerOptions = {
        root: null,
        rootMargin: '0px',
        threshold: 0.5
    };

    const sectionObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const id = entry.target.id;
                if (id === 'hero') {
                    currentSectionIndex = 0;
                    currentColorTheme = colorThemes.hero;
                } else if (id === 'features') {
                    currentSectionIndex = 1;
                    currentColorTheme = colorThemes.features;
                } else if (id === 'how-it-works') {
                    currentSectionIndex = 2;
                    currentColorTheme = colorThemes.howItWorks;
                } else if (id === 'stats') {
                    currentSectionIndex = 3;
                    currentColorTheme = colorThemes.stats;
                    startCounterAnimation();
                } else if (id === 'cta') {
                    currentSectionIndex = 4;
                    currentColorTheme = colorThemes.cta;
                }
                currentCamTarget = cameraTargets[currentSectionIndex];
                
                // Update cursor color based on section
                const c = currentColorTheme[0];
                cursor.style.background = `radial-gradient(circle, rgba(${c.r*255},${c.g*255},${c.b*255},0.15) 0%, rgba(0,0,0,0) 70%)`;
            }
        });
    }, observerOptions);

    sections.forEach(section => sectionObserver.observe(section));

    // Element Animation Observer
    const animateElements = document.querySelectorAll('.slide-in-left, .slide-in-right, .scale-up, .fade-up');
    const elementObserver = new IntersectionObserver((entries) => {
        entries.forEach((entry, index) => {
            if (entry.isIntersecting) {
                setTimeout(() => {
                    entry.target.classList.add('is-visible');
                }, index * 100); // Stagger effect
                elementObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.2 });

    animateElements.forEach(el => elementObserver.observe(el));

    // Counter Animation
    let countersStarted = false;
    function startCounterAnimation() {
        if (countersStarted) return;
        countersStarted = true;
        
        const counters = document.querySelectorAll('.stat-value');
        const speed = 200; 

        counters.forEach(counter => {
            const target = +counter.getAttribute('data-target');
            const prefix = counter.getAttribute('data-prefix') || '';
            const suffix = counter.getAttribute('data-suffix') || '';
            let count = 0;
            const inc = target / speed;

            const updateCount = () => {
                count += inc;
                if (count < target) {
                    if (target === 999) {
                        counter.innerText = Math.ceil(count);
                    } else {
                        counter.innerText = prefix + Math.ceil(count) + suffix;
                    }
                    requestAnimationFrame(updateCount);
                } else {
                    if (target === 999) { // specific case for infinity
                        counter.innerText = '∞';
                    } else {
                        counter.innerText = prefix + target + suffix;
                    }
                }
            };
            updateCount();
        });
    }

    // Parallax Hero Text
    const heroContent = document.querySelector('.hero-content');
    
    // Animation Loop
    function animate() {
        requestAnimationFrame(animate);
        time += 0.005;

        // Smooth Camera interpolation
        camera.position.z += (currentCamTarget.z - camera.position.z) * 0.05;
        camera.position.y += (currentCamTarget.y - camera.position.y) * 0.05;
        particles.rotation.x += (currentCamTarget.rotX - particles.rotation.x) * 0.05;
        particles.rotation.y += (currentCamTarget.rotY - particles.rotation.y) * 0.05;

        // Constant gentle rotation
        particles.rotation.y += 0.001;
        particles.rotation.z += 0.0005;

        // Mouse interaction mapped to 3D space
        const targetX = (mouseX / window.innerWidth) * 2 - 1;
        const targetY = -(mouseY / window.innerHeight) * 2 + 1;
        
        // Parallax effect on hero
        if (heroContent && currentSectionIndex === 0) {
            heroContent.style.transform = `translate(${targetX * 20}px, ${-targetY * 20}px)`;
        }

        // Particle dynamics
        const positions = particles.geometry.attributes.position.array;
        const colors = particles.geometry.attributes.color.array;

        for (let i = 0; i < particleCount; i++) {
            const i3 = i * 3;
            
            // Breathing motion
            const ix = initialPositions[i3];
            const iy = initialPositions[i3+1];
            const iz = initialPositions[i3+2];
            
            positions[i3] = ix + Math.sin(time * 2 + ix) * 2;
            positions[i3+1] = iy + Math.cos(time * 2 + iy) * 2;
            positions[i3+2] = iz + Math.sin(time * 2 + iz) * 2;

            // Color transition
            const targetColor = currentColorTheme[i % currentColorTheme.length];
            colors[i3] += (targetColor.r - colors[i3]) * 0.02;
            colors[i3+1] += (targetColor.g - colors[i3+1]) * 0.02;
            colors[i3+2] += (targetColor.b - colors[i3+2]) * 0.02;
        }

        particles.geometry.attributes.position.needsUpdate = true;
        particles.geometry.attributes.color.needsUpdate = true;

        renderer.render(scene, camera);
    }

    // Resize Handler
    window.addEventListener('resize', () => {
        camera.aspect = window.innerWidth / window.innerHeight;
        camera.updateProjectionMatrix();
        renderer.setSize(window.innerWidth, window.innerHeight);
    });

    // Start animation
    animate();
});
