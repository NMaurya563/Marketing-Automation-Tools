import React, { useEffect, useState } from 'react';
import { Card, CardContent, Typography, Chip, Stack, Box } from '@mui/material';
import axios from 'axios';
import { API_ENDPOINTS } from '../../config';

interface EmailRecord {
  id: number;
  recipient_email: string;
  company_name: string | null;
  contact_person: string | null;
  sector: string | null;
  state: string | null;
  sent_at: string;
  success: boolean;
  open_count?: number;
  click_count?: number;
}

const OpenStatus: React.FC = () => {
  const [records, setRecords] = useState<EmailRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await axios.get(API_ENDPOINTS.EMAIL_RECORDS);
        if (!Array.isArray(res.data)) throw new Error('Unexpected response');
        setRecords(res.data);
      } catch (e: any) {
        setError(e?.message || 'Failed to load records');
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  return (
    <Box sx={{ py: 4 }}>
      <Typography variant="h4" gutterBottom>
        Email Open & Click Status
      </Typography>
      {error && (
        <Typography color="error" sx={{ mb: 2 }}>{error}</Typography>
      )}
      {loading ? (
        <Typography>Loading...</Typography>
      ) : (
        <Stack spacing={2}>
          {records.map((r) => (
            <Card key={r.id} variant="outlined">
              <CardContent>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Box>
                    <Typography variant="h6">{r.company_name || 'Unknown Company'}</Typography>
                    <Typography variant="body2" color="text.secondary">
                      {r.contact_person || 'Contact'} • {r.recipient_email}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Sent: {new Date(r.sent_at).toLocaleString()}
                    </Typography>
                  </Box>
                  <Stack direction="row" spacing={1}>
                    <Chip
                      color={r.success ? 'success' : 'error'}
                      label={r.success ? 'Sent' : 'Failed'}
                    />
                    <Chip
                      color={(r.open_count || 0) > 0 ? 'primary' : 'default'}
                      label={(r.open_count || 0) > 0 ? `Opened (${r.open_count})` : 'Not Opened'}
                    />
                    <Chip
                      color={(r.click_count || 0) > 0 ? 'secondary' : 'default'}
                      label={(r.click_count || 0) > 0 ? `Clicked (${r.click_count})` : 'No Clicks'}
                    />
                  </Stack>
                </Box>
              </CardContent>
            </Card>
          ))}
        </Stack>
      )}
    </Box>
  );
};

export default OpenStatus;


