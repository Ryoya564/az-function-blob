import os
import logging
from datetime import datetime, timezone

import azure.functions as func
import psycopg2

app = func.FunctionApp()


def update_file_status(file_name: str) -> None:
    conn_str = os.environ.get("POSTGRES_CONNECTION_STRING")
    if not conn_str:
        logging.error("POSTGRES_CONNECTION_STRING is not set")
        return

    try:
        conn = psycopg2.connect(conn_str)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE files SET status = %s, uploaded_at = %s, updated_at = %s WHERE file_name = %s",
                    ("uploaded", datetime.now(timezone.utc), datetime.now(timezone.utc), file_name),
                )
                if cur.rowcount == 0:
                    logging.warning("No record found for file_name: %s", file_name)
                else:
                    logging.info("Updated status to 'uploaded' for file_name: %s", file_name)
            conn.commit()
        finally:
            conn.close()
    except Exception:
        logging.exception("Failed to update file status for: %s", file_name)


@app.blob_trigger(
    arg_name="myblob",
    path="samples-workitems/{name}",
    connection="AzureWebJobsStorage",
)
def blob_trigger(myblob: func.InputStream):
    logging.info(
        "Blob trigger processed blob. Name: %s, Size: %d bytes",
        myblob.name,
        myblob.length,
    )

    # Extract file name from blob path (e.g. "samples-workitems/test.txt" -> "test.txt")
    blob_name = myblob.name
    if blob_name and "/" in blob_name:
        file_name = blob_name.rsplit("/", 1)[1]
    else:
        file_name = blob_name

    logging.info("Updating file status for: %s", file_name)
    update_file_status(file_name)
    logging.info("File status update completed for: %s", file_name)
