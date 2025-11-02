from pipeline.ingestion import run_ingestion_pipeline

def main():
    print("--- Starting direct ingestion test ---")
    test_files = ["uploads/test.txt"]
    test_urls = ["http://example.com"]
    # Using a video that is known to have a transcript
    test_yt_links = ["https://www.youtube.com/watch?v=dQw4w9WgXcQ"]

    try:
        run_ingestion_pipeline(
            file_paths=test_files,
            urls=test_urls,
            yt_links=test_yt_links
        )
        print("--- Direct ingestion test finished successfully ---")
    except Exception as e:
        print(f"--- Direct ingestion test failed: {e} ---")

if __name__ == "__main__":
    main()
