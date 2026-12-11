import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ClaimStatusBadge } from '../components/claims/ClaimStatusBadge';

describe('ClaimStatusBadge', () => {
  it('renders approved and rejected badges with expected labels and classes', () => {
    const { rerender } = render(<ClaimStatusBadge status="APPROVED" />);
    const approved = screen.getByText('Approved');
    expect(approved).toBeInTheDocument();
    expect(approved).toHaveClass('badge-status-green');

    rerender(<ClaimStatusBadge status="REJECTED" />);
    const rejected = screen.getByText('Rejected');
    expect(rejected).toBeInTheDocument();
    expect(rejected).toHaveClass('badge-status-red');

    rerender(<ClaimStatusBadge status="ADDITIONAL_INFO_REQUIRED" />);
    expect(screen.getByText('Additional Info Required')).toHaveClass('badge-status-yellow');
  });
});
