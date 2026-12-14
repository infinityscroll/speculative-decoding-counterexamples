CXXFLAGS ?= -O3 -Wall -Wextra -std=c++17
clustered.so: clustered.cpp
	$(CXX) $(CXXFLAGS) -fPIC -shared $< -o $@
trace.so: trace.cpp clustered.cpp
	$(CXX) $(CXXFLAGS) -fPIC -shared $< -o $@
