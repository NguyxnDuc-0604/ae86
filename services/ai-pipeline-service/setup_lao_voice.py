"""Download the pinned public Lao model once; speech generation then works offline."""
from huggingface_hub import snapshot_download
from app.services.lao_voice import MODEL_ID, MODEL_REVISION, model_directory


if __name__ == '__main__':
    directory = model_directory()
    snapshot_download(repo_id=MODEL_ID, revision=MODEL_REVISION, local_dir=str(directory),
        allow_patterns=['config.json', 'tokenizer_config.json', 'special_tokens_map.json',
                        'vocab.json', 'model.safetensors', 'pytorch_model.bin', 'README.md', 'LICENSE*'])
    print(f'Lao model installed: {directory}')
