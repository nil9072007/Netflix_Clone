document.addEventListener("DOMContentLoaded", function () {
  // Initialize tooltips
  var tooltipTriggerList = [].slice.call(
    document.querySelectorAll('[data-toggle="tooltip"]')
  );
  var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
    return new bootstrap.Tooltip(tooltipTriggerEl);
  });

  // Handle subscription form currency conversion
  const subscriptionSelect = document.querySelector(
    'select[name="subscription_level"]'
  );
  const currencySelect = document.querySelector('select[name="currency"]');
  const priceDisplay = document.getElementById("price-display");

  if (subscriptionSelect && currencySelect && priceDisplay) {
    const prices = {
      1: 4.99, // Level 1
      2: 7.99, // Level 2
      3: 9.99, // Level 3
    };

    const currencySymbols = {
      GBP: "£",
      USD: "$",
      EUR: "€",
      JPY: "¥",
    };

    function updatePrice() {
      const subscriptionLevel = subscriptionSelect.value;
      const currency = currencySelect.value;
      const priceGBP = prices[subscriptionLevel];

      // Fetch converted price
      fetch(
        `/api/currency_conversion?from=GBP&to=${currency}&amount=${priceGBP}`
      )
        .then((response) => response.json())
        .then((data) => {
          const symbol = currencySymbols[currency] || "£";
          priceDisplay.textContent = `${symbol}${data.converted_amount.toFixed(
            2
          )}`;
        })
        .catch((error) => {
          console.error("Error fetching currency conversion:", error);
          const symbol = currencySymbols[currency] || "£";
          priceDisplay.textContent = `${symbol}${priceGBP.toFixed(2)}`;
        });
    }

    subscriptionSelect.addEventListener("change", updatePrice);
    currencySelect.addEventListener("change", updatePrice);

    // Initialize price display
    updatePrice();
  }

  // Handle movie card hover effects
  const movieCards = document.querySelectorAll(".movie-card");
  movieCards.forEach((card) => {
    card.addEventListener("mouseenter", function () {
      this.querySelector(".movie-overlay").style.opacity = "1";
    });

    card.addEventListener("mouseleave", function () {
      this.querySelector(".movie-overlay").style.opacity = "0";
    });
  });

  // Handle video player modal
  const playButtons = document.querySelectorAll(".play-button");
  playButtons.forEach((button) => {
    button.addEventListener("click", function () {
      const movieId = this.getAttribute("data-movie-id");
      if (movieId) {
        // In a real application, this would fetch the video URL
        // For this example, we'll just show the modal
        const videoModal = document.getElementById("videoPlayerModal");
        if (videoModal) {
          $(videoModal).modal("show");
        }
      }
    });
  });

  // Handle form validation
  const forms = document.querySelectorAll(".needs-validation");
  Array.from(forms).forEach((form) => {
    form.addEventListener(
      "submit",
      (event) => {
        if (!form.checkValidity()) {
          event.preventDefault();
          event.stopPropagation();
        }
        form.classList.add("was-validated");
      },
      false
    );
  });

  // Handle device switching warning
  const deviceWarning = document.getElementById("device-switch-warning");
  if (deviceWarning) {
    const daysRemaining = deviceWarning.getAttribute("data-days-remaining");
    if (daysRemaining > 0) {
      deviceWarning.style.display = "block";
      document.querySelector("#days-remaining").textContent = daysRemaining;
    }
  }

  // Handle admin charts
  const revenueChart = document.getElementById("revenueChart");
  if (revenueChart) {
    // Revenue chart would be initialized here
    // This is handled in the admin dashboard template
  }

  const subscriptionChart = document.getElementById("subscriptionChart");
  if (subscriptionChart) {
    // Subscription chart would be initialized here
    // This is handled in the admin dashboard template
  }
});

// Utility function to format currency
function formatCurrency(amount, currency = "GBP") {
  const currencySymbols = {
    GBP: "£",
    USD: "$",
    EUR: "€",
    JPY: "¥",
  };

  const symbol = currencySymbols[currency] || "£";
  return `${symbol}${amount.toFixed(2)}`;
}

// Utility function to format date
function formatDate(date) {
  const options = { year: "numeric", month: "long", day: "numeric" };
  return new Date(date).toLocaleDateString(undefined, options);
}
