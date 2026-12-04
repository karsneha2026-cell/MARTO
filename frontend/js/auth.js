// MARTO Login and Signup Animation

const authContainer = document.getElementById("authContainer");
const showSignup = document.getElementById("showSignup");
const showSignupMobile = document.getElementById("showSignupMobile");
const showLoginMobile = document.getElementById("showLoginMobile");
const overlayContent = document.getElementById("overlayContent");

// Switch to Signup
function openSignup() {
    authContainer.classList.add("show-signup");

    overlayContent.innerHTML = `
        <h1>Welcome Back! 💚</h1>
        <p>Already have an account? Login and continue your fresh shopping journey.</p>
        <button id="showLogin" type="button">Login</button>
    `;

    document.getElementById("showLogin").addEventListener("click", openLogin);
}

// Switch to Login
function openLogin() {
    authContainer.classList.remove("show-signup");

    overlayContent.innerHTML = `
        <h1>Hello, Friend! 👋</h1>
        <p>New to MARTO? Create your account and enjoy fresh shopping.</p>
        <button id="showSignup" type="button">Sign Up</button>
    `;

    document.getElementById("showSignup").addEventListener("click", openSignup);
}

// Button events
showSignup.addEventListener("click", openSignup);
showSignupMobile.addEventListener("click", (event) => {
    event.preventDefault();
    openSignup();
});

showLoginMobile.addEventListener("click", (event) => {
    event.preventDefault();
    openLogin();
});
// SHOW / HIDE PASSWORD

function togglePassword(inputId, button) {

    const passwordInput = document.getElementById(inputId);

    if (passwordInput.type === "password") {
        passwordInput.type = "text";
        button.textContent = "🙈";
    } else {
        passwordInput.type = "password";
        button.textContent = "👁️";
    }

}
// MARTO FORM SUBMISSION

const loginForm = document.getElementById("loginForm");
const signupForm = document.getElementById("signupForm");
const successScreen = document.getElementById("successScreen");

// Login submission
loginForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const email = document.getElementById("loginEmail").value;
    const password = document.getElementById("loginPassword").value;

    if (!loginForm.checkValidity()) return;

    try {
        const response = await fetch("https://marto-tc7o.onrender.com/api/login", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                email: email,
                password: password
            })
        });

        const result = await response.json();

        if (!response.ok) {
            alert(result.error || "Login failed!");
            return;
        }

        localStorage.setItem("martoUser", JSON.stringify(result.user));
        localStorage.setItem("martoToken", result.token);
        if (result.user.role === "admin") {
            window.location.href = "index.html";
        } else {
            authContainer.style.display = "none";
            successScreen.style.display = "flex";
        }

    } catch (error) {
        alert("Unable to connect to MARTO server!");
    }
});

// Signup submission
signupForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const name = document.getElementById("signupName").value;
    const email = document.getElementById("signupEmail").value;
    const password = document.getElementById("signupPassword").value;
    const confirmPassword = document.getElementById("confirmPassword").value;

    if (password !== confirmPassword) {
        alert("Passwords do not match! Please try again.");
        return;
    }

    if (signupForm.checkValidity()) {
        try {
            const response = await fetch("https://marto-tc7o.onrender.com/api/register", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    name: name,
                    email: email,
                    password: password
                })
            });

            const result = await response.json();

            if (response.ok) {
                signupForm.style.display = "none";
                document.getElementById("signupSuccess").style.display = "block";
            } else {
                alert(result.error);
            }

        } catch (error) {
            alert("Unable to connect to MARTO server!");
        }
    }
});

// GO TO LOGIN BUTTON
document.getElementById("goToLogin").addEventListener("click", function() {

    document.getElementById("signupSuccess").style.display = "none";

    signupForm.reset();

    openLogin();

});
function forgotPassword(event) {
    event.preventDefault();

    const email = prompt("Enter your registered email:");

    if (!email) return;

    const newPassword = prompt("Enter your new password (minimum 8 characters):");

    if (!newPassword || newPassword.length < 8) {
        alert("Password must contain at least 8 characters.");
        return;
    }

    fetch("https://marto-tc7o.onrender.com/api/simple-reset-password", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            email: email,
            new_password: newPassword
        })
    })
    .then(response => response.json())
    .then(data => {
        alert(data.message);
    })
    .catch(() => {
        alert("Unable to connect to MARTO server.");
    });
}