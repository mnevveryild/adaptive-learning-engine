import { HttpErrorResponse } from '@angular/common/http';

/** The backend's own message (FastAPI puts it in `detail`) is already written for the user. */
export function errorMessage(error: HttpErrorResponse): string {
  if (error.status === 0) {
    return 'The backend is not reachable. Is it running?';
  }
  const detail = error.error?.detail;
  return typeof detail === 'string' ? detail : 'Something went wrong. Please try again.';
}
