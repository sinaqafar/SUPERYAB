#!/usr/bin/env python3
"""Make RestrictedContentDL delete each downloaded file right after upload.

Applied at image build time to the pinned upstream source. Every edit
asserts the exact upstream text, so the build fails loudly if the source
ever changes instead of silently patching the wrong place.
"""
from pathlib import Path

UTILS = Path("helpers/utils.py")


def replace(path, old, new, count=1):
    text = path.read_text()
    found = text.count(old)
    assert found == count, (
        f"{path}: expected {count} match(es), found {found} for:\n{old[:200]}"
    )
    path.write_text(text.replace(old, new, count))


# 1) send_media: always delete the local file after the upload finishes,
#    even when the upload raises.
replace(
    UTILS,
    '''async def send_media(
    bot, message, media_path, media_type, caption, caption_entities,
    progress_message, start_time, forward_chat_id=None
):
    file_size = os.path.getsize(media_path)
''',
    '''async def _send_media_impl(
    bot, message, media_path, media_type, caption, caption_entities,
    progress_message, start_time, forward_chat_id=None
):
    file_size = os.path.getsize(media_path)
''',
)

with UTILS.open("a") as handle:
    handle.write('''

async def send_media(
    bot, message, media_path, media_type, caption, caption_entities,
    progress_message, start_time, forward_chat_id=None
):
    """Upload the media, then always remove its local file from disk."""
    try:
        return await _send_media_impl(
            bot, message, media_path, media_type, caption, caption_entities,
            progress_message, start_time, forward_chat_id
        )
    finally:
        cleanup_download(media_path)
''')

# 2) media groups: clean every downloaded file when the upload section ends,
#    even if an upload raises.
replace(
    UTILS,
    '''            await progress_message.delete()

        if forward_chat_id and sent_messages:
''',
    '''            await progress_message.delete()
        finally:
            for path in temp_paths:
                cleanup_download(path)

        if forward_chat_id and sent_messages:
''',
)

# 3) media-group fallback: delete each file as soon as its own upload ends.
replace(
    UTILS,
    '''                    if sent:
                        sent_messages.append(sent)
                except Exception as individual_e:
                    await message.reply(
                        f"Failed to upload individual media: {individual_e}"
                    )
''',
    '''                    if sent:
                        sent_messages.append(sent)
                except Exception as individual_e:
                    await message.reply(
                        f"Failed to upload individual media: {individual_e}"
                    )
                finally:
                    cleanup_download(media.media)
''',
)
