// Registration page: catch mismatched passwords before the form is sent.
const registrationForm = document.getElementById('registration-form');
if (registrationForm) {
  registrationForm.addEventListener('submit', (event) => {
    const password = document.getElementById('password').value;
    const confirmation = document.getElementById('confirm-password').value;
    if (password !== confirmation) {
      event.preventDefault();
      alert('Passwords do not match');
    }
  });
}

// OTP page: request a new code.
const resendButton = document.getElementById('resend-otp');
if (resendButton) {
  resendButton.addEventListener('click', async () => {
    try {
      const response = await fetch('/resend_otp', { method: 'POST' });
      const body = await response.json();
      alert(body.message || body.error);
    } catch (error) {
      alert('An error occurred while resending the OTP');
    }
  });
}
