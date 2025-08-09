#!/bin/bash

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
INSTALL_DIR="/usr/local/opt/pylon"
BIN_DIR="/usr/local/bin"
PYLON_CMD="pylon"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}===========================================\n   Pylon CLI Installation Script\n===========================================${NC}"
echo ""

if [[ "$OSTYPE" != "darwin"* ]]; then
    echo -e "${RED}Error: This tool is designed for macOS only.${NC}"
    exit 1
fi

if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is required but not installed.${NC}"
    echo -e "${YELLOW}Please install Python 3.8 or higher from https://www.python.org/${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
REQUIRED_VERSION="3.8"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo -e "${RED}Error: Python $REQUIRED_VERSION or higher is required. Found: $PYTHON_VERSION${NC}"
    exit 1
fi

echo -e "${GREEN}✓${NC} Python $PYTHON_VERSION detected"

if [ -d "$INSTALL_DIR" ]; then
    echo -e "${YELLOW}Warning: Pylon is already installed at $INSTALL_DIR${NC}"
    read -p "Do you want to reinstall? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${YELLOW}Installation cancelled.${NC}"
        exit 0
    fi
    echo -e "${YELLOW}Removing existing installation...${NC}"
    rm -rf "$INSTALL_DIR"
    rm -f "$BIN_DIR/$PYLON_CMD"
fi

echo -e "${BLUE}Creating installation directory...${NC}"
sudo mkdir -p "$INSTALL_DIR"
sudo cp -r "$SCRIPT_DIR"/* "$INSTALL_DIR/"
sudo chown -R $(whoami) "$INSTALL_DIR"

echo -e "${BLUE}Creating virtual environment...${NC}"
python3 -m venv "$INSTALL_DIR/venv"

echo -e "${BLUE}Activating virtual environment...${NC}"
source "$INSTALL_DIR/venv/bin/activate"

echo -e "${BLUE}Installing Python dependencies...${NC}"
pip install --upgrade pip > /dev/null 2>&1
pip install -r "$INSTALL_DIR/requirements.txt" > /dev/null 2>&1

echo -e "${GREEN}✓${NC} Dependencies installed successfully"

echo -e "${BLUE}Creating CLI wrapper...${NC}"
cat > "$INSTALL_DIR/pylon-wrapper" << 'EOF'
#!/bin/bash

INSTALL_DIR="/usr/local/opt/pylon"
source "$INSTALL_DIR/venv/bin/activate"
export PYTHONPATH="$INSTALL_DIR:$PYTHONPATH"
python3 -m pylon.cli "$@"
EOF

chmod +x "$INSTALL_DIR/pylon-wrapper"

echo -e "${BLUE}Creating symlink in global path...${NC}"
sudo ln -sf "$INSTALL_DIR/pylon-wrapper" "$BIN_DIR/$PYLON_CMD"

if ! echo "$PATH" | grep -q "$BIN_DIR"; then
    echo -e "${YELLOW}Note: $BIN_DIR is not in your PATH.${NC}"
    echo -e "${YELLOW}Add the following line to your shell configuration:${NC}"
    echo -e "${GREEN}export PATH=\"$BIN_DIR:\$PATH\"${NC}"
    
    SHELL_NAME=$(basename "$SHELL")
    if [[ "$SHELL_NAME" == "zsh" ]]; then
        SHELL_CONFIG="$HOME/.zshrc"
    elif [[ "$SHELL_NAME" == "bash" ]]; then
        SHELL_CONFIG="$HOME/.bash_profile"
    else
        SHELL_CONFIG="your shell configuration file"
    fi
    
    if [[ "$SHELL_CONFIG" != "your shell configuration file" ]]; then
        read -p "Would you like to add it to $SHELL_CONFIG automatically? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            echo "" >> "$SHELL_CONFIG"
            echo "# Added by Pylon installer" >> "$SHELL_CONFIG"
            echo "export PATH=\"$BIN_DIR:\$PATH\"" >> "$SHELL_CONFIG"
            echo -e "${GREEN}✓${NC} PATH updated in $SHELL_CONFIG"
            echo -e "${YELLOW}Please restart your terminal or run: source $SHELL_CONFIG${NC}"
        fi
    fi
fi

echo -e "${BLUE}Verifying installation...${NC}"
if "$BIN_DIR/$PYLON_CMD" --version > /dev/null 2>&1; then
    VERSION=$("$BIN_DIR/$PYLON_CMD" --version 2>&1 | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' || echo "unknown")
    echo -e "${GREEN}✓${NC} Pylon v$VERSION installed successfully!"
else
    echo -e "${YELLOW}⚠${NC} Installation completed but verification failed."
    echo -e "${YELLOW}Try running: $PYLON_CMD --help${NC}"
fi

echo ""
echo -e "${GREEN}===========================================\n   Installation Complete!\n===========================================${NC}"
echo ""
echo -e "You can now use the ${BLUE}$PYLON_CMD${NC} command from anywhere."
echo -e "Run ${BLUE}$PYLON_CMD --help${NC} to get started."
echo ""

if [[ "$OSTYPE" == "darwin"* ]]; then
    if ! pgrep -x "iTerm" > /dev/null; then
        echo -e "${YELLOW}Note: iTerm2 is not currently running.${NC}"
        echo -e "${YELLOW}Make sure iTerm2 is installed and running to use Pylon.${NC}"
    fi
fi