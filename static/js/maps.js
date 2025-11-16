/**
 * Ablemate Maps Integration
 * Handles Google Maps functionality throughout the application
 */

class AblemateMap {
    constructor() {
        this.map = null;
        this.marker = null;
        this.geocoder = null;
        this.autocomplete = null;
        this.defaultCenter = { lat: 40.7128, lng: -74.0060 }; // New York City
        this.defaultZoom = 12;
        
        // Bind methods
        this.initMap = this.initMap.bind(this);
        this.initTaskMap = this.initTaskMap.bind(this);
    }
    
    // Initialize main map for task creation
    initMap() {
        // Check if Google Maps is loaded
        if (typeof google === 'undefined') {
            console.error('Google Maps not loaded');
            return;
        }
        
        const mapElement = document.getElementById('map');
        if (!mapElement) {
            console.error('Map element not found');
            return;
        }
        
        // Initialize geocoder
        this.geocoder = new google.maps.Geocoder();
        
        // Map options
        const mapOptions = {
            zoom: this.defaultZoom,
            center: this.defaultCenter,
            mapTypeControl: false,
            fullscreenControl: false,
            streetViewControl: false,
            styles: this.getMapStyles()
        };
        
        // Create map
        this.map = new google.maps.Map(mapElement, mapOptions);
        
        // Create marker
        this.marker = new google.maps.Marker({
            map: this.map,
            draggable: true,
            title: 'Task Location',
            icon: this.getCustomMarkerIcon()
        });
        
        // Setup event listeners
        this.setupMapEventListeners();
        
        // Setup autocomplete for location input
        this.setupAutocomplete();
        
        // Try to get user's current location
        this.getCurrentLocationAndCenter();
        
        console.log('Map initialized successfully');
    }
    
    // Initialize map for task details view
    initTaskMap() {
        if (typeof google === 'undefined') {
            console.error('Google Maps not loaded');
            return;
        }
        
        const mapElement = document.getElementById('taskMap');
        if (!mapElement) {
            return; // Not on task details page
        }
        
        // Get task coordinates from page data
        const taskLat = parseFloat(mapElement.dataset.lat);
        const taskLng = parseFloat(mapElement.dataset.lng);
        
        if (isNaN(taskLat) || isNaN(taskLng)) {
            console.error('Invalid task coordinates');
            return;
        }
        
        const taskLocation = { lat: taskLat, lng: taskLng };
        
        // Map options
        const mapOptions = {
            zoom: 15,
            center: taskLocation,
            mapTypeControl: false,
            fullscreenControl: false,
            streetViewControl: false,
            styles: this.getMapStyles()
        };
        
        // Create map
        const taskMap = new google.maps.Map(mapElement, mapOptions);
        
        // Create marker for task location
        new google.maps.Marker({
            position: taskLocation,
            map: taskMap,
            title: 'Task Location',
            icon: this.getCustomMarkerIcon('#dc3545') // Red marker for task
        });
        
        // Add info window
        const infoWindow = new google.maps.InfoWindow({
            content: `
                <div class="p-2">
                    <h6 class="mb-1">Task Location</h6>
                    <p class="mb-0 small text-muted">${mapElement.dataset.address || 'Task address'}</p>
                </div>
            `
        });
        
        // Show info window on marker click
        const marker = taskMap.markers?.[0];
        if (marker) {
            marker.addListener('click', () => {
                infoWindow.open(taskMap, marker);
            });
        }
        
        console.log('Task map initialized successfully');
    }
    
    // Setup map event listeners
    setupMapEventListeners() {
        // Marker drag event
        this.marker.addListener('dragend', (event) => {
            const position = event.latLng;
            this.updateLocationFromCoordinates(position.lat(), position.lng());
        });
        
        // Map click event
        this.map.addListener('click', (event) => {
            const position = event.latLng;
            this.marker.setPosition(position);
            this.updateLocationFromCoordinates(position.lat(), position.lng());
        });
    }
    
    // Setup Google Places Autocomplete
    setupAutocomplete() {
        const locationInput = document.getElementById('locationInput');
        if (!locationInput) return;
        
        this.autocomplete = new google.maps.places.Autocomplete(locationInput, {
            types: ['establishment', 'geocode'],
            fields: ['place_id', 'geometry', 'formatted_address', 'name']
        });
        
        // Bias results to current map viewport
        this.autocomplete.bindTo('bounds', this.map);
        
        // Listen for place selection
        this.autocomplete.addListener('place_changed', () => {
            const place = this.autocomplete.getPlace();
            
            if (!place.geometry) {
                console.error('No geometry found for place');
                return;
            }
            
            // Update map and marker
            const location = place.geometry.location;
            this.map.setCenter(location);
            this.map.setZoom(16);
            this.marker.setPosition(location);
            
            // Update form fields
            this.updateFormFields(location.lat(), location.lng(), place.formatted_address);
        });
    }
    
    // Get current location and center map
    getCurrentLocationAndCenter() {
        if (navigator.geolocation) {
            navigator.geolocation.getCurrentPosition(
                (position) => {
                    const userLocation = {
                        lat: position.coords.latitude,
                        lng: position.coords.longitude
                    };
                    
                    this.map.setCenter(userLocation);
                    this.marker.setPosition(userLocation);
                    
                    // Reverse geocode to get address
                    this.updateLocationFromCoordinates(userLocation.lat, userLocation.lng);
                },
                (error) => {
                    console.warn('Geolocation error:', error.message);
                    // Use default location
                    this.marker.setPosition(this.defaultCenter);
                },
                {
                    enableHighAccuracy: true,
                    timeout: 10000,
                    maximumAge: 300000
                }
            );
        } else {
            console.warn('Geolocation not supported');
            this.marker.setPosition(this.defaultCenter);
        }
    }
    
    // Update location from coordinates
    updateLocationFromCoordinates(lat, lng) {
        const latLng = new google.maps.LatLng(lat, lng);
        
        this.geocoder.geocode({ location: latLng }, (results, status) => {
            if (status === 'OK' && results[0]) {
                const address = results[0].formatted_address;
                this.updateFormFields(lat, lng, address);
            } else {
                console.error('Geocoding error:', status);
            }
        });
    }
    
    // Update form fields with location data
    updateFormFields(lat, lng, address) {
        const locationInput = document.getElementById('locationInput');
        const latInput = document.getElementById('latitude') || document.querySelector('input[name="latitude"]');
        const lngInput = document.getElementById('longitude') || document.querySelector('input[name="longitude"]');
        
        if (locationInput && address) {
            locationInput.value = address;
        }
        
        if (latInput) {
            latInput.value = lat;
        }
        
        if (lngInput) {
            lngInput.value = lng;
        }
        
        // Trigger change events
        [locationInput, latInput, lngInput].forEach(input => {
            if (input) {
                input.dispatchEvent(new Event('change', { bubbles: true }));
            }
        });
    }
    
    // Get custom marker icon
    getCustomMarkerIcon(color = '#0d6efd') {
        return {
            path: google.maps.SymbolPath.CIRCLE,
            fillColor: color,
            fillOpacity: 1,
            strokeColor: '#ffffff',
            strokeWeight: 3,
            scale: 10
        };
    }
    
    // Get custom map styles
    getMapStyles() {
        return [
            {
                featureType: 'poi',
                elementType: 'labels',
                stylers: [{ visibility: 'off' }]
            },
            {
                featureType: 'road',
                elementType: 'labels.icon',
                stylers: [{ visibility: 'off' }]
            },
            {
                featureType: 'transit',
                elementType: 'labels',
                stylers: [{ visibility: 'off' }]
            }
        ];
    }
    
    // Calculate distance between two points
    calculateDistance(lat1, lng1, lat2, lng2) {
        const R = 6371; // Earth's radius in kilometers
        const dLat = this.toRadians(lat2 - lat1);
        const dLng = this.toRadians(lng2 - lng1);
        
        const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
                  Math.cos(this.toRadians(lat1)) * Math.cos(this.toRadians(lat2)) *
                  Math.sin(dLng / 2) * Math.sin(dLng / 2);
        
        const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
        const distance = R * c;
        
        return distance;
    }
    
    // Convert degrees to radians
    toRadians(degrees) {
        return degrees * (Math.PI / 180);
    }
    
    // Format distance for display
    formatDistance(distance) {
        if (distance < 1) {
            return `${Math.round(distance * 1000)}m`;
        } else {
            return `${distance.toFixed(1)}km`;
        }
    }
    
    // Get directions between two points
    getDirections(origin, destination, callback) {
        const directionsService = new google.maps.DirectionsService();
        
        directionsService.route({
            origin: origin,
            destination: destination,
            travelMode: google.maps.TravelMode.DRIVING
        }, (result, status) => {
            if (status === 'OK') {
                callback(null, result);
            } else {
                callback(new Error(`Directions request failed: ${status}`));
            }
        });
    }
    
    // Create a map with multiple markers
    createMultiMarkerMap(mapElement, locations) {
        if (!mapElement || !locations.length) return;
        
        const bounds = new google.maps.LatLngBounds();
        
        const mapOptions = {
            mapTypeControl: false,
            fullscreenControl: false,
            streetViewControl: false,
            styles: this.getMapStyles()
        };
        
        const map = new google.maps.Map(mapElement, mapOptions);
        
        locations.forEach((location, index) => {
            const marker = new google.maps.Marker({
                position: { lat: location.lat, lng: location.lng },
                map: map,
                title: location.title || `Location ${index + 1}`,
                icon: this.getCustomMarkerIcon(location.color || '#0d6efd')
            });
            
            if (location.infoWindow) {
                const infoWindow = new google.maps.InfoWindow({
                    content: location.infoWindow
                });
                
                marker.addListener('click', () => {
                    infoWindow.open(map, marker);
                });
            }
            
            bounds.extend(marker.getPosition());
        });
        
        // Fit map to show all markers
        if (locations.length > 1) {
            map.fitBounds(bounds);
        } else {
            map.setCenter(locations[0]);
            map.setZoom(15);
        }
    }
    
    // Validate coordinates
    isValidCoordinate(lat, lng) {
        return !isNaN(lat) && !isNaN(lng) && 
               lat >= -90 && lat <= 90 && 
               lng >= -180 && lng <= 180;
    }
}

// Create global instance
const ablemateMap = new AblemateMap();

// Global functions for backward compatibility
window.initMap = ablemateMap.initMap;
window.initTaskMap = ablemateMap.initTaskMap;

// Export the class for advanced usage
window.AblemateMap = AblemateMap;
window.ablemateMap = ablemateMap;

// Auto-initialize maps when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    // Initialize main map if element exists
    if (document.getElementById('map')) {
        // Wait for Google Maps to be available
        if (typeof google !== 'undefined') {
            ablemateMap.initMap();
        } else {
            // Retry after a delay
            setTimeout(() => {
                if (typeof google !== 'undefined') {
                    ablemateMap.initMap();
                }
            }, 1000);
        }
    }
    
    // Initialize task map if element exists
    if (document.getElementById('taskMap')) {
        if (typeof google !== 'undefined') {
            ablemateMap.initTaskMap();
        } else {
            setTimeout(() => {
                if (typeof google !== 'undefined') {
                    ablemateMap.initTaskMap();
                }
            }, 1000);
        }
    }
});

// Error handling for maps
window.addEventListener('error', (e) => {
    if (e.message.includes('Google Maps') || e.message.includes('google is not defined')) {
        console.error('Google Maps failed to load. Please check your API key and connection.');
        
        // Show user-friendly error message
        const mapElements = document.querySelectorAll('#map, #taskMap');
        mapElements.forEach(element => {
            element.innerHTML = `
                <div class="d-flex align-items-center justify-content-center h-100 text-muted">
                    <div class="text-center">
                        <i class="fas fa-map-marked-alt fa-3x mb-3"></i>
                        <p>Map temporarily unavailable</p>
                        <small>Please refresh the page or try again later</small>
                    </div>
                </div>
            `;
        });
    }
});
