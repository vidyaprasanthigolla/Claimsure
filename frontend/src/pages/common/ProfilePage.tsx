import { useState } from 'react';
import { toast } from 'react-toastify';
import { useAuth } from '../../context/AuthContext';
import { authService } from '../../services/authService';
import { extractApiErrorMessage } from '../../utils/formatters';

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name ?? '');
  const [phone, setPhone] = useState(user?.phone ?? '');
  const [savingProfile, setSavingProfile] = useState(false);

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [savingPassword, setSavingPassword] = useState(false);

  const handleProfileSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    try {
      await authService.updateProfile({
        full_name: fullName.trim(),
        phone: phone.trim() || null,
      });
      await refreshUser();
      toast.success('Profile updated.');
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Unable to update profile.'));
    } finally {
      setSavingProfile(false);
    }
  };

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingPassword(true);
    try {
      await authService.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      toast.success('Password changed successfully.');
      setCurrentPassword('');
      setNewPassword('');
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Unable to change password.'));
    } finally {
      setSavingPassword(false);
    }
  };

  return (
    <div style={{ maxWidth: '720px' }}>
      <h4 className="fw-bold mb-1">My Profile</h4>
      <p className="text-muted small mb-4">Manage your account details and password</p>

      <div className="card border-0 shadow-sm mb-4">
        <div className="card-header bg-white border-bottom py-3">
          <h6 className="fw-semibold mb-0">Account Information</h6>
        </div>
        <div className="card-body">
          <form onSubmit={handleProfileSave}>
            <div className="mb-3">
              <label className="form-label small fw-semibold">Email</label>
              <input type="text" className="form-control form-control-sm" value={user?.email ?? ''} disabled />
            </div>
            <div className="mb-3">
              <label className="form-label small fw-semibold">Full Name</label>
              <input
                type="text"
                className="form-control form-control-sm"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
                minLength={2}
              />
            </div>
            <div className="mb-3">
              <label className="form-label small fw-semibold">Phone</label>
              <input
                type="text"
                className="form-control form-control-sm"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
              />
            </div>
            <button type="submit" className="btn btn-primary btn-sm" disabled={savingProfile}>
              {savingProfile ? 'Saving...' : 'Save Changes'}
            </button>
          </form>
        </div>
      </div>

      <div className="card border-0 shadow-sm">
        <div className="card-header bg-white border-bottom py-3">
          <h6 className="fw-semibold mb-0">Change Password</h6>
        </div>
        <div className="card-body">
          <form onSubmit={handlePasswordChange}>
            <div className="mb-3">
              <label className="form-label small fw-semibold">Current Password</label>
              <input
                type="password"
                className="form-control form-control-sm"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                required
              />
            </div>
            <div className="mb-3">
              <label className="form-label small fw-semibold">New Password</label>
              <input
                type="password"
                className="form-control form-control-sm"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                minLength={8}
                required
              />
              <div className="form-text">Minimum 8 characters including letters and numbers.</div>
            </div>
            <button type="submit" className="btn btn-outline-primary btn-sm" disabled={savingPassword}>
              {savingPassword ? 'Updating...' : 'Update Password'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
