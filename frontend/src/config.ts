const isBrowser = typeof window !== 'undefined' && !!window.location;
const isDevPort3000 = isBrowser && window.location.port === '3000';
const nonDevOrigin = isBrowser && !isDevPort3000 ? window.location.origin : undefined;

export const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || nonDevOrigin || 'http://localhost:8000';

export const API_ENDPOINTS = {
  EMAIL_RECORDS: `${API_BASE_URL}/api/email-records`,
  SEND_EMAILS: `${API_BASE_URL}/send-emails`,
  SCHEDULE_EMAILS: `${API_BASE_URL}/schedule-emails`,
  SMS_RECORDS: `${API_BASE_URL}/api/sms-records`,
  SEND_SMS: `${API_BASE_URL}/send-sms`,
  WHATSAPP_RECORDS: `${API_BASE_URL}/api/whatsapp-records`,
  SEND_WHATSAPP: `${API_BASE_URL}/send-whatsapp`,
}; 