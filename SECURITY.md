# Security and credential rotation

## Immediate actions (repository owner)

1. Treat the MySQL password previously committed to `db.yaml` and the former Flask `secret_key` in `app.py` as public. Rotate both where used; do not reuse those values. Existing sessions should be invalidated by changing the Flask secret.
2. Configure deployment secrets using `FLASK_SECRET_KEY`, `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DB` as environment variables or a secret manager. Never commit live `.env` files. The app fails closed when required secrets are missing.
3. **Old Git commits still contain the original secrets.** After rotation, coordinate Git history rewriting across every clone/fork with `git-filter-repo` or BFG, force-push responsibly, and review GitHub's sensitive-data removal guidance. Deleting secrets from the latest branch is not enough.
4. Enable GitHub secret scanning, push protection (if available), and dependency alerts under repository security settings.
5. Review MySQL, app, and hosting logs for unexpected access. This repository alone cannot establish whether any credential was used.
6. Legacy database passwords were stored in plaintext. Current code upgrades those records to Werkzeug hashes after successful login. Require password resets for users to eliminate plaintext records promptly; confirm the `user.password` column can hold at least 255 characters before deployment.
7. Deploy only over HTTPS. Set `FLASK_COOKIE_SECURE=true` for HTTPS; set it to `false` only for local HTTP development.
8. Existing HTML forms do not provide CSRF tokens. Add CSRF protection before making this a public production service, and rate limit login attempts.

## Local setup

Install dependencies from `requirements.txt`, create a separate MySQL user with minimum permissions, set the environment variables from `.env.example`, and start with `flask --app app run` for development. Do not deploy Flask's development server publicly.

## Limitations

This patch stops new plaintext passwords from being stored by registration routes, but it does not automatically encrypt historical database records or rotate credentials in live infrastructure. Database schema, account resets, secret management, CSRF and deployment hardening still need operator action.
