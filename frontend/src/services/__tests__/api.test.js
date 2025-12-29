import axios from 'axios';
import * as api from '../api';

jest.mock('axios');

describe('API Service', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    localStorage.clear();
  });

  describe('login', () => {
    it('calls login endpoint and stores token', async () => {
      const mockResponse = {
        data: {
          access_token: 'test-token',
          user: { username: 'testuser' }
        }
      };
      axios.post.mockResolvedValue(mockResponse);

      const result = await api.login('testuser', 'testpass');

      expect(axios.post).toHaveBeenCalledWith('/api/auth/login', {
        username: 'testuser',
        password: 'testpass'
      });
      expect(localStorage.getItem('token')).toBe('test-token');
      expect(result).toEqual(mockResponse.data);
    });

    it('handles login errors', async () => {
      axios.post.mockRejectedValue(new Error('Invalid credentials'));

      await expect(api.login('testuser', 'wrongpass')).rejects.toThrow();
    });
  });

  describe('getEnvironments', () => {
    it('fetches environments with auth token', async () => {
      localStorage.setItem('token', 'test-token');
      const mockResponse = { data: [{ id: 1, name: 'Test Env' }] };
      axios.get.mockResolvedValue(mockResponse);

      const result = await api.getEnvironments();

      expect(axios.get).toHaveBeenCalledWith('/api/environments', {
        headers: { Authorization: 'Bearer test-token' }
      });
      expect(result).toEqual(mockResponse.data);
    });
  });
});

