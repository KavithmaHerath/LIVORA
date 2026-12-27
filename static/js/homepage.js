document.addEventListener("DOMContentLoaded", function () {

    "use strict";

    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches;

    /* =====================================================
       1. NEW ARRIVALS CAROUSEL
    ===================================================== */

    document.querySelectorAll("[data-carousel-prev]").forEach(function (button) {

        button.addEventListener("click", function () {

            const trackId = button.getAttribute("data-carousel-prev");
            const track = document.getElementById(trackId);

            if (!track) return;

            const firstCard = track.querySelector(".livora-product-card");

            if (!firstCard) return;

            const gap = parseFloat(
                window.getComputedStyle(track).gap
            ) || 0;

            const amount = firstCard.getBoundingClientRect().width + gap;

            track.parentElement.scrollBy({
                left: -amount,
                behavior: reducedMotion ? "auto" : "smooth"
            });

        });

    });

    document.querySelectorAll("[data-carousel-next]").forEach(function (button) {

        button.addEventListener("click", function () {

            const trackId = button.getAttribute("data-carousel-next");
            const track = document.getElementById(trackId);

            if (!track) return;

            const firstCard = track.querySelector(".livora-product-card");

            if (!firstCard) return;

            const gap = parseFloat(
                window.getComputedStyle(track).gap
            ) || 0;

            const amount = firstCard.getBoundingClientRect().width + gap;

            track.parentElement.scrollBy({
                left: amount,
                behavior: reducedMotion ? "auto" : "smooth"
            });

        });

    });

    /* =====================================================
       2. CUSTOMER REVIEWS CAROUSEL
    ===================================================== */

    const reviewTrack = document.getElementById("reviewCarouselTrack");
    const reviewDotsContainer = document.getElementById("reviewCarouselDots");

    const reviewPrevious = document.getElementById("reviewPrevious");
    const reviewNext = document.getElementById("reviewNext");

    if (reviewTrack && reviewDotsContainer) {

        const reviewCards = Array.from(
            reviewTrack.querySelectorAll(".review-card")
        );

        let reviewPage = 0;
        let reviewPageCount = 1;

        function getReviewsPerPage() {

            if (window.innerWidth <= 600) return 1;
            if (window.innerWidth <= 1000) return 2;

            return 3;

        }

        function getPageCount() {

            return Math.max(
                1,
                Math.ceil(reviewCards.length / getReviewsPerPage())
            );

        }

        function showReviewPage(page) {

            if (!reviewCards.length) return;

            const perPage = getReviewsPerPage();

            reviewPageCount = getPageCount();

            reviewPage = Math.max(
                0,
                Math.min(page, reviewPageCount - 1)
            );

            const firstCard = reviewCards[reviewPage * perPage];

            if (firstCard) {

                reviewTrack.style.transform =
                    "translateX(-" + firstCard.offsetLeft + "px)";

            }

            const dots = reviewDotsContainer.querySelectorAll(".review-dot");

            dots.forEach(function (dot, index) {

                const isActive = index === reviewPage;

                dot.classList.toggle("is-active", isActive);

                if (isActive) {
                    dot.setAttribute("aria-current", "true");
                } else {
                    dot.removeAttribute("aria-current");
                }

            });

            if (reviewPrevious) {
                reviewPrevious.disabled = reviewPage === 0;
            }

            if (reviewNext) {
                reviewNext.disabled =
                    reviewPage >= reviewPageCount - 1;
            }

        }

        function buildReviewDots() {

            reviewDotsContainer.innerHTML = "";

            reviewPageCount = getPageCount();

            for (let index = 0; index < reviewPageCount; index++) {

                const dot = document.createElement("button");

                dot.type = "button";
                dot.className = "review-dot";

                dot.setAttribute(
                    "aria-label",
                    "Show customer reviews page " + (index + 1)
                );

                dot.addEventListener("click", function () {
                    showReviewPage(index);
                });

                reviewDotsContainer.appendChild(dot);

            }

            showReviewPage(0);

        }

        if (reviewPrevious) {

            reviewPrevious.addEventListener("click", function () {
                showReviewPage(reviewPage - 1);
            });

        }

        if (reviewNext) {

            reviewNext.addEventListener("click", function () {
                showReviewPage(reviewPage + 1);
            });

        }

        let reviewResizeTimer = null;

        window.addEventListener("resize", function () {

            window.clearTimeout(reviewResizeTimer);

            reviewResizeTimer = window.setTimeout(function () {
                buildReviewDots();
            }, 150);

        });

        buildReviewDots();

    }

    /* =====================================================
       3. SCROLL REVEAL ANIMATIONS
    ===================================================== */

    /* Cards that had no reveal animation before */
    document.querySelectorAll(
        ".new-arrivals-section .livora-product-card, .review-card"
    ).forEach(function (card) {
        card.classList.add("reveal-on-scroll");
    });

    const revealElements = document.querySelectorAll(".reveal-on-scroll");

    function reveal(element, delay) {

        element.style.transitionDelay = delay + "ms";
        element.classList.add("is-visible");

        /* Remove the delay afterwards so hover stays quick */
        window.setTimeout(function () {
            element.style.transitionDelay = "";
        }, delay + 900);

    }

    if ("IntersectionObserver" in window && !reducedMotion) {

        const revealObserver = new IntersectionObserver(
            function (entries, observer) {

                let order = 0;

                entries.forEach(function (entry) {

                    if (entry.isIntersecting) {

                        /* Items appearing together follow one another */
                        reveal(entry.target, Math.min(order, 5) * 120);
                        order += 1;

                        observer.unobserve(entry.target);

                    }

                });

            },
            {
                threshold: 0.12,
                rootMargin: "0px 0px -35px 0px"
            }
        );

        revealElements.forEach(function (element) {
            revealObserver.observe(element);
        });

    } else {

        revealElements.forEach(function (element) {
            element.classList.add("is-visible");
        });

    }


    /* =====================================================
       4. PRODUCT CARD KEYBOARD FOCUS
    ===================================================== */

    document.querySelectorAll(
        ".featured-selection-card, .livora-product-card"
    ).forEach(function (card) {

        card.addEventListener("focusin", function () {
            card.classList.add("is-focused");
        });

        card.addEventListener("focusout", function () {
            card.classList.remove("is-focused");
        });

    });


    /* =====================================================
       5. SCROLL PROGRESS LINE AND HERO DEPTH
    ===================================================== */

    if (!reducedMotion) {

        const progress = document.createElement("div");
        progress.className = "lv-progress";
        progress.setAttribute("aria-hidden", "true");
        document.body.appendChild(progress);

        const heroImage = document.querySelector(".lv-hero-image");
        let waiting = false;

        function onScroll() {

            const distance =
                document.documentElement.scrollHeight - window.innerHeight;

            const amount = distance > 0 ? window.scrollY / distance : 0;

            progress.style.transform = "scaleX(" + amount + ")";

            /* The photo moves a little slower than the page (desktop only) */
            if (heroImage) {
                heroImage.style.translate =
                    window.innerWidth > 700 && window.scrollY < 700
                        ? "0 " + window.scrollY * 0.15 + "px"
                        : "";
            }

            waiting = false;

        }

        window.addEventListener("scroll", function () {

            if (!waiting) {
                waiting = true;
                window.requestAnimationFrame(onScroll);
            }

        }, { passive: true });

        onScroll();

    }

});