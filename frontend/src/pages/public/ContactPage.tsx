import { useState } from 'react';
import { toast } from 'react-toastify';
import { PublicNavbar } from './PublicNavbar';

export function ContactPage() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !email.trim() || !message.trim()) {
      toast.error('Please fill in all fields.');
      return;
    }
    toast.success('Thank you! Your inquiry has been recorded.');
    setName('');
    setEmail('');
    setMessage('');
  };

  return (
    <div className="min-vh-100 d-flex flex-column bg-app-light">
      <PublicNavbar />
      <main className="container py-5 flex-grow-1" style={{ maxWidth: '640px' }}>
        <div className="card border-0 shadow-sm p-4">
          <h2 className="fw-bold mb-1">Contact Support</h2>
          <p className="text-muted small mb-4">
            Questions about your policy or claim status? Send us a message.
          </p>
          <form onSubmit={handleSubmit}>
            <div className="mb-3">
              <label className="form-label small fw-semibold">Full Name</label>
              <input
                type="text"
                className="form-control"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </div>
            <div className="mb-3">
              <label className="form-label small fw-semibold">Email</label>
              <input
                type="email"
                className="form-control"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div className="mb-3">
              <label className="form-label small fw-semibold">Message</label>
              <textarea
                rows={4}
                className="form-control"
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                required
              />
            </div>
            <button type="submit" className="btn btn-primary btn-sm px-4">
              Send Message
            </button>
          </form>
        </div>
      </main>
    </div>
  );
}
