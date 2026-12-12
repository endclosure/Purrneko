import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlencode, urlparse

api_url = "https://nekobot.xyz/api/image"

categories = [
    "neko",
    "holo",
]

pink = "\033[38;2;255;105;180m"
white = "\033[97m"
reset = "\033[0m"


def fetch_image(category):
    params = urlencode({"type": category})

    request = urllib.request.Request(
        f"{api_url}?{params}",
        headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
            "Accept": "application/json",
        },
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    if not data.get("message"):
        raise RuntimeError("API returned no image")

    image_url = data["message"]

    parsed = urlparse(image_url)

    if parsed.scheme != "https" or not parsed.hostname:
        raise RuntimeError("API returned invalid image URL")

    return image_url


def download_image(url, destination):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "PurrNeko/1.0"},
    )

    with urllib.request.urlopen(request, timeout=40) as response:
        content_type = response.headers.get("Content-Type", "")
        if not content_type.startswith("image/"):
            raise RuntimeError("api no image")

        destination.write_bytes(response.read())


def detect_format():
    env = os.environ
    term = env.get("TERM", "").lower()
    program = env.get("TERM_PROGRAM", "").lower()

    if (
        env.get("KITTY_WINDOW_ID")
        or env.get("GHOSTTY_RESOURCES_DIR")
        or env.get("WEZTERM_PANE")
        or "kitty" in term
        or "ghostty" in term
        or program in {"wezterm", "ghostty"}
    ):
        return "kitty"

    if env.get("ITERM_SESSION_ID") or program == "iterm.app":
        return "iterm"

    if term.startswith(("foot", "mlterm", "contour", "yaft")) or "sixel" in term:
        return "sixels"

    return "symbols"


def display_image(path, output_format):
    chafa = shutil.which("chafa")

    if not chafa:
        print("chafa not installed")
        print("install with: sudo pacman -S chafa")
        return

    if output_format == "auto":
        output_format = detect_format()

    subprocess.run(
        [
            chafa,
            "--format", output_format,
            "--colors", "full",
            "--color-space", "din99d",
            "--work", "9",
            "--scale", "max",
            "--passthrough", "auto",
            str(path),
        ],
        check=True,
    )


def run(args):
    while True:
        try:
            print(f"{pink}[*] Fetching a picture from api... {reset}")

            image_url = fetch_image(args.type)

            if args.save:
                destination = Path(args.save).expanduser()
                destination.parent.mkdir(parents=True, exist_ok=True)

                download_image(image_url, destination)
                image_path = destination

                print(f"{white}[+] Saved to {destination} {reset}")
            else:
                with tempfile.NamedTemporaryFile(
                    suffix=".png",
                    delete=False,
                ) as temp:
                    image_path = Path(temp.name)

                try:
                    download_image(image_url, image_path)
                    display_image(image_path, args.format)
                finally:
                    image_path.unlink(missing_ok=True)

            if not args.loop:
                break

            print(f"{pink}[*] waiting {args.delay} seconds...{reset}")
            time.sleep(args.delay)

        except KeyboardInterrupt:
            print("\nbye")
            break

        except Exception as error:
            print(f"\n{pink}[!] Error: {error}{reset}")
            sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        prog="purrneko",
        description="A cute anime image viewer for your terminal...",
    )

    parser.add_argument(
        "-t",
        "--type",
        choices=categories,
        default="neko",
        help="image category (default: %(default)s)",
    )

    parser.add_argument(
        "-s",
        "--save",
        help="save image to a file",
    )

    parser.add_argument(
        "-f",
        "--format",
        choices=["auto", "symbols", "kitty", "iterm", "sixels"],
        default="auto",
        help="display format; auto picks the best for your terminal (default: %(default)s)",
    )

    parser.add_argument(
        "-l",
        "--loop",
        action="store_true",
        help="continuosly fetch images",
    )

    parser.add_argument(
        "-d",
        "--delay",
        type=int,
        default=10,
        help="seconds to wait between images (default: %(default)s)",
    )

    args = parser.parse_args()

    if args.delay < 1:
        parser.error("delay must be atleast 1 second.")

    run(args)


if __name__ == "__main__":
    main()
