# ============================================================
# Dockerfile (Containerized Execution)
# ============================================================
# WHY-FILE: Package and run the continuous intelligence pipeline
#           in a reproducible container environment.
# REQ: uv-based project with pyproject.toml and uv.lock present.

# ============================================================
# BASE IMAGE
# ============================================================
# WHY: Use a minimal official Python image for consistency.
FROM python:3.14-slim

# ============================================================
# SET WORKING DIRECTORY
# ============================================================
# WHY: All commands run relative to /app inside the container.
WORKDIR /app

# ============================================================
# COPY PROJECT FILES
# ============================================================
# WHY: Bring all project code and configuration into container.
COPY . .

# ============================================================
# ASSEMBLE: INSTALL TOOLING
# ============================================================
# WHY: Install uv to manage Python and dependencies.
RUN pip install --no-cache-dir uv

# ============================================================
# ASSEMBLE: INSTALL DEPENDENCIES
# ============================================================
# WHY: Use the committed lockfile and the dependency groups defined in pyproject.toml.
RUN uv sync --locked

# ============================================================
# EXECUTE: RUN APPLICATION
# ============================================================
# WHY: Run the custom onboarding portal monitor.
CMD ["uv", "run", "--locked", "python", "-m", "cintel.portal_monitor"]
