let jobs = [];
const API = "https://jobhub-5fnm.onrender.com/api";
// Get logged-in user
function getCurrentUser() {
    return JSON.parse(localStorage.getItem("jobhubUser") || "null");
}


// Update Homepage Navigation
function updateNavigation() {
    const user = getCurrentUser();

    const navButtons = document.getElementById("navButtons");
    const userArea = document.getElementById("userArea");
    const welcomeUser = document.getElementById("welcomeUser");

    if (user) {
        navButtons.style.display = "none";
        userArea.style.display = "flex";

        welcomeUser.textContent = "Hi, " + user.name;
    } else {
        navButtons.style.display = "flex";
        userArea.style.display = "none";
    }
}


// Open Dashboard
function openDashboard() {
    const user = getCurrentUser();

    if (!user) {
        openModal("loginModal");
        return;
    }

    if (user.role === "client") {
        window.location.href = "client-dashboard.html";
    }
    else if (user.role === "company") {
        window.location.href = "company-dashboard.html";
    }
    else if (user.role === "admin") {
        window.location.href = "admin-dashboard.html";
    }
    else {
        alert("Dashboard not available.");
    }
}
function getUsers() {
    return JSON.parse(localStorage.getItem("jobhubUsers") || "[]");
}

function getCurrentUser() {
    return JSON.parse(localStorage.getItem("jobhubUser") || "null");
}
async function loadJobs() {
    try {
        const response = await fetch(API + "/jobs");

        if (!response.ok) {
            throw new Error("Failed to load jobs");
        }

        const data = await response.json();

        jobs = data.map(job => ({
            id: job.id,
            company: job.company_name || "Company",
            logo: "",
            title: job.title,
            category: job.category,
            location: job.location,
            salary: job.salary || "Not specified",
            type: job.job_type || "Full Time"
        }));

        displayJobs(jobs);

    } catch (error) {
        console.error("Jobs loading error:", error);
        document.getElementById("noJobs").textContent =
            "Unable to load jobs. Please try again.";
        document.getElementById("noJobs").style.display = "block";
    }
}
function displayJobs(list) {
    const container = document.getElementById("jobsContainer");
    const noJobs = document.getElementById("noJobs");

    container.innerHTML = "";

    if (list.length === 0) {
        noJobs.style.display = "block";
        return;
    }

    noJobs.style.display = "none";

    list.forEach(job => {
        const card = document.createElement("div");
        card.className = "job-card";

        card.innerHTML = `
            <div class="job-top">
                <div class="company-logo">
                    <img src="${job.logo}" alt="${job.company}"
                    onerror="this.style.display='none';this.parentElement.innerHTML='<i class=\\'fa-solid fa-building\\'></i>'">
                </div>
                <div>
                    <div class="company-name">${job.company}</div>
                    <span class="job-type">${job.type}</span>
                </div>
            </div>
            <h3>${job.title}</h3>
            <div class="job-info">
                <span><i class="fa-solid fa-location-dot"></i> ${job.location}</span>
                <span><i class="fa-solid fa-wallet"></i> ${job.salary}</span>
                <span><i class="fa-solid fa-briefcase"></i> ${job.category}</span>
            </div>
            <button class="apply-btn" onclick="applyJob(${job.id})">
                Apply Now <i class="fa-solid fa-arrow-right"></i>
            </button>
        `;
        container.appendChild(card);
    });
}

function searchJobs() {
    const keyword = document.getElementById("searchInput").value.toLowerCase().trim();
    const location = document.getElementById("locationInput").value.toLowerCase().trim();

    const result = jobs.filter(job =>
        (job.title.toLowerCase().includes(keyword) ||
         job.company.toLowerCase().includes(keyword) ||
         job.category.toLowerCase().includes(keyword)) &&
        job.location.toLowerCase().includes(location)
    );

    displayJobs(result);
    document.getElementById("jobs").scrollIntoView({behavior:"smooth"});
}

function filterCategory(category) {
    const result = jobs.filter(job => job.category === category);
    displayJobs(result);
    document.getElementById("jobs").scrollIntoView({behavior:"smooth"});
}

function showAllJobs() {
    document.getElementById("searchInput").value = "";
    document.getElementById("locationInput").value = "";
    displayJobs(jobs);
}

function openModal(id) {
    document.getElementById(id).style.display = "flex";
}

function closeModal(id) {
    document.getElementById(id).style.display = "none";
}

function switchModal(closeId, openId) {
    closeModal(closeId);
    openModal(openId);
}


async function registerUser(event) {
    event.preventDefault();

    const name = document.getElementById("registerName").value.trim();
    const email = document.getElementById("registerEmail").value.trim();
    const password = document.getElementById("registerPassword").value;
    const role = document.getElementById("registerRole").value;
    const companyName = document.getElementById("companyName").value.trim();

    if (password.length < 8) {
        alert("Password must be at least 8 characters.");
        return;
    }

    if (!role) {
        alert("Please select account type.");
        return;
    }

    if (role === "company" && !companyName) {
        alert("Please enter company name.");
        return;
    }
    try {
        const response = await fetch(API + "/register", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            credentials: "include",
            body: JSON.stringify({
                name: name,
                email: email,
                password: password,
                role: role,
                company_name: companyName
            })
        });

        const data = await response.json();

        if (response.ok) {
            alert("Registration successful! Please login now.");
            document.getElementById("registerForm").reset();
        } else {
            alert(data.error || "Registration failed.");
        }

    } catch (error) {
        console.error("Registration error:", error);
        alert("Backend connection failed. Please check Flask server.");
    }
}


async function loginUser(event) {
    event.preventDefault();

    const email = document.getElementById("loginEmail").value.trim();
    const password = document.getElementById("loginPassword").value;

    try {
        const response = await fetch(API + "/login", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            credentials: "include",
            body: JSON.stringify({
                email: email,
                password: password
            })
        });

        const data = await response.json();

        if (response.ok) {
            localStorage.setItem("jobhubUser", JSON.stringify({
                name: data.name,
                email: email,
                role: data.role
            }));

            alert("Login successful!");

            window.location.href = "client-dashboard.html";
           
if (data.role === "company") {
    window.location.href = "company-dashboard.html";
} else if (data.role === "client") {
    window.location.href = "client-dashboard.html";
} else if (data.role === "admin") {
    window.location.href = "admin-dashboard.html";
} else {
    window.location.href = "index.html";
}


        } else {
            alert(data.error || "Invalid email or password.");
        }

    } catch (error) {
        console.error("Login error:", error);
        alert("Backend connection failed. Please check Flask server.");
    }
}


function logoutUser() {
    localStorage.removeItem("jobhubUser");
    updateNavigation();
    displayApplications();
    alert("You have logged out.");
}

function openDashboard() {
    const user = getCurrentUser();

    if (!user) {
        openModal("loginModal");
        return;
    }

    if (user.role === "client") {
        window.location.href = "client-dashboard.html";
    }
    else if (user.role === "company") {
        window.location.href = "company-dashboard.html";
    }
    else if (user.role === "admin") {
        window.location.href = "admin-dashboard.html";
    }
    else {
        alert("Dashboard not available.");
    }
}

function applyJob(id) {
    const user = getCurrentUser();

    if (!user) {
        alert("Please login before applying.");
        openModal("loginModal");
        return;
    }

    const job = jobs.find(item => item.id === id);
    let applications = JSON.parse(localStorage.getItem("jobhubApplications") || "[]");

    const alreadyApplied = applications.some(item =>
        item.id === id && item.email === user.email
    );

    if (alreadyApplied) {
        alert("You have already applied for this job.");
        return;
    }

    applications.push({
        id: job.id,
        title: job.title,
        company: job.company,
        email: user.email
    });

    localStorage.setItem("jobhubApplications", JSON.stringify(applications));

    alert("Application submitted successfully!");
    displayApplications();
}

function displayApplications() {
    const list = document.getElementById("applicationsList");
    const user = getCurrentUser();

    list.innerHTML = "";

    if (!user) {
        list.innerHTML = "<p>Please login to see your applications.</p>";
        return;
    }

    const applications = JSON.parse(localStorage.getItem("jobhubApplications") || "[]");
    const userApplications = applications.filter(item => item.email === user.email);

    if (userApplications.length === 0) {
        list.innerHTML = "<p>You have not applied for any jobs yet.</p>";
        return;
    }

    userApplications.forEach(item => {
        list.innerHTML += `
            <div class="application-item">
                <h3>${item.title}</h3>
                <p><i class="fa-solid fa-building"></i> ${item.company}</p>
                <p><i class="fa-solid fa-circle-check"></i> Application Submitted</p>
            </div>
        `;
    });
}

function toggleMenu() {
    document.getElementById("navLinks").classList.toggle("show");
}

// Form event listeners
document.getElementById("registerForm").addEventListener("submit", registerUser);
document.getElementById("loginForm").addEventListener("submit", loginUser);

// Close modal when clicking outside the form box
document.querySelectorAll(".modal").forEach(modal => {
    modal.addEventListener("click", function(event) {
        if (event.target === modal) {
            closeModal(modal.id);
        }
    });
});

// Initial website setup
loadJobs();
updateNavigation();
displayApplications();

const registerRole = document.getElementById("registerRole");
const companyName = document.getElementById("companyName");

if (registerRole && companyName) {
    registerRole.addEventListener("change", function () {
        if (this.value === "company") {
            companyName.style.display = "block";
            companyName.required = true;
        } else {
            companyName.style.display = "none";
            companyName.required = false;
            companyName.value = "";
        }
    });
}
