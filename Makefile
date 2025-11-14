.PHONY: demo clean

demo:
	@echo "Running demo (requires sudo)..."
	sudo python3 demo_vpc.py

clean:
	@echo "Running cleanup..."
	./cleanup.sh
