FROM python:3.12-slim

WORKDIR /app
COPY requirements-dashboard.txt ./
RUN pip install --no-cache-dir -r requirements-dashboard.txt tzdata \
    && useradd --create-home --uid 10001 dashboard \
    && mkdir /app/.dashboard \
    && chown dashboard:dashboard /app/.dashboard

COPY --chown=dashboard:dashboard dashboard.py report_data.py shopify_tool.py admin.py ./
COPY --chown=dashboard:dashboard web/ ./web/

USER dashboard
EXPOSE 8765
CMD ["python", "-u", "dashboard.py", "--host", "0.0.0.0"]
