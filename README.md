# Pulse

Pulse is a small website uptime monitor. You add a website, it checks it every 10 seconds, draws the response times and records when the site goes down and when it comes back.

![Pulse dashboard](screenshots/app-running2.png)

Docker Hub: https://hub.docker.com/r/najeebullahii/pulse

## Build and run

You need Docker with Docker Compose.

Create a file called `.env` in the project folder:

```text
DOCKERHUB_USER=your-dockerhub-username
DB_PASSWORD=choose-a-password
```

Then build and start everything:

```bash
docker compose up -d --build
```

Open http://localhost:8080. To stop it, run `docker compose down`.

## Services

- `web`: the Flask app served by Gunicorn. It shows the dashboard and takes new websites.
- `checker`: a Python script that visits each website and saves the result. It uses the same image as `web` with a different command.
- `database`: PostgreSQL 16.

The database has to be healthy before `web` starts, and `web` has to be healthy before `checker` starts.

## How the volume works

PostgreSQL stores its files in a named volume, `pulse-data`, mounted at `/var/lib/postgresql/data`. The volume lives outside the container, so the websites and their history survive `docker compose down` and `up`. Running `docker compose down -v` deletes it.

## How the containers communicate

All three containers are on one network, `pulse-network`. `web` and `checker` reach the database using its service name, `database`. They never talk to each other directly: the checker writes results to the database and the web app reads them. The database has no published port, and the dashboard is only open to the computer it runs on.

## Screenshots

### Application build
![Build](screenshots/app-build.png)

### Docker image
![Images](screenshots/docker-images.png)

### Compose images
![Compose images](screenshots/compose-images.png)

### Running containers
![Running containers](screenshots/docker-compose.png)

### Volume
![Volume](screenshots/docker-volumes.png)

### Network
![Network](screenshots/docker-network.png)

### Docker Hub
![Docker Hub](screenshots/dockerhub-repository.png)
