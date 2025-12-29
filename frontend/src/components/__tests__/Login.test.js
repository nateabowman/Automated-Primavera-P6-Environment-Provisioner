import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import Login from '../Login';

// Mock the API service
jest.mock('../../services/api', () => ({
  login: jest.fn(),
}));

import * as api from '../../services/api';

describe('Login Component', () => {
  const mockOnLogin = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders login form', () => {
    render(<Login onLogin={mockOnLogin} />);
    expect(screen.getByLabelText(/username/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /login/i })).toBeInTheDocument();
  });

  it('handles login submission', async () => {
    api.login.mockResolvedValue({ access_token: 'test-token', user: { username: 'testuser' } });
    
    render(<Login onLogin={mockOnLogin} />);
    
    fireEvent.change(screen.getByLabelText(/username/i), { target: { value: 'testuser' } });
    fireEvent.change(screen.getByLabelText(/password/i), { target: { value: 'testpass' } });
    fireEvent.click(screen.getByRole('button', { name: /login/i }));
    
    await waitFor(() => {
      expect(api.login).toHaveBeenCalledWith('testuser', 'testpass');
      expect(mockOnLogin).toHaveBeenCalled();
    });
  });

  it('displays error on login failure', async () => {
    api.login.mockRejectedValue(new Error('Invalid credentials'));
    
    render(<Login onLogin={mockOnLogin} />);
    
    fireEvent.change(screen.getByLabelText(/username/i), { target: { value: 'testuser' } });
    fireEvent.change(screen.getByLabelText(/password/i), { target: { value: 'wrongpass' } });
    fireEvent.click(screen.getByRole('button', { name: /login/i }));
    
    await waitFor(() => {
      expect(screen.getByText(/invalid credentials/i)).toBeInTheDocument();
    });
  });
});

