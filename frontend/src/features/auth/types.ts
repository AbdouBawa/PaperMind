/** Datentypen der Backend-API für die Anmeldung (siehe docs/api.md). */

export interface AuthStatus {
  /** Ohne gesetztes Passwort ist keine Anmeldung nötig. */
  password_set: boolean;
  logged_in: boolean;
}
