import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TouchableOpacity,
  ScrollView,
  StyleSheet,
  Alert,
  Image,
  ActivityIndicator,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useAuthStore } from '../../store/authStore';
import axios from 'axios';
import Constants from 'expo-constants';

const API_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL;

export default function AvatarScreen() {
  const { user } = useAuthStore();
  const [success, setSuccess] = useState(5);
  const [sociality, setSociality] = useState(5);
  const [mood, setMood] = useState(5);
  const [avatarImage, setAvatarImage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [todayRated, setTodayRated] = useState(false);

  useEffect(() => {
    loadTodayRating();
    loadLatestAvatar();
  }, []);

  const loadTodayRating = async () => {
    try {
      const today = new Date().toISOString().split('T')[0];
      const response = await axios.get(`${API_URL}/api/ratings/${today}`, {
        headers: { Authorization: `Bearer ${user?.token}` },
      });
      
      if (response.data) {
        setSuccess(response.data.success);
        setSociality(response.data.sociality);
        setMood(response.data.mood);
        setAvatarImage(response.data.avatar_image);
        setTodayRated(true);
      }
    } catch (error) {
      console.error('Error loading today rating:', error);
    }
  };

  const loadLatestAvatar = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/ratings/latest`, {
        headers: { Authorization: `Bearer ${user?.token}` },
      });
      
      if (response.data?.avatar_image) {
        setAvatarImage(response.data.avatar_image);
      }
    } catch (error) {
      console.error('Error loading latest avatar:', error);
    }
  };

  const submitRating = async () => {
    setLoading(true);
    try {
      const today = new Date().toISOString().split('T')[0];
      const response = await axios.post(
        `${API_URL}/api/ratings`,
        {
          date: today,
          success,
          sociality,
          mood,
        },
        { headers: { Authorization: `Bearer ${user?.token}` } }
      );

      setAvatarImage(response.data.avatar_image);
      setTodayRated(true);
      Alert.alert('Success!', 'Your rating has been saved and your avatar has been updated!');
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Failed to save rating');
    } finally {
      setLoading(false);
    }
  };

  const RatingSlider = ({
    label,
    value,
    onChange,
  }: {
    label: string;
    value: number;
    onChange: (value: number) => void;
  }) => (
    <View style={styles.sliderContainer}>
      <View style={styles.sliderHeader}>
        <Text style={styles.sliderLabel}>{label}</Text>
        <View style={styles.valueContainer}>
          <Text style={styles.valueText}>{value}</Text>
          <Text style={styles.valueMax}>/10</Text>
        </View>
      </View>
      <View style={styles.dotsContainer}>
        {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((num) => (
          <TouchableOpacity
            key={num}
            style={[
              styles.dot,
              value >= num && styles.dotActive,
            ]}
            onPress={() => onChange(num)}
          >
            <Text style={[styles.dotText, value >= num && styles.dotTextActive]}>
              {num}
            </Text>
          </TouchableOpacity>
        ))}
      </View>
    </View>
  );

  return (
    <ScrollView style={styles.container}>
      <View style={styles.avatarSection}>
        <Text style={styles.title}>Your Avatar</Text>
        <View style={styles.avatarContainer}>
          {avatarImage ? (
            <Image
              source={{ uri: `data:image/png;base64,${avatarImage}` }}
              style={styles.avatar}
              resizeMode="contain"
            />
          ) : (
            <View style={styles.avatarPlaceholder}>
              <Ionicons name="person-circle-outline" size={120} color="#8E8E93" />
              <Text style={styles.placeholderText}>Rate your day to generate avatar</Text>
            </View>
          )}
        </View>
      </View>

      <View style={styles.ratingSection}>
        <Text style={styles.sectionTitle}>Rate Your Day</Text>
        <Text style={styles.sectionSubtitle}>
          {todayRated ? 'Update your ratings' : 'How was your day today?'}
        </Text>

        <RatingSlider label="Success" value={success} onChange={setSuccess} />
        <RatingSlider label="Sociality" value={sociality} onChange={setSociality} />
        <RatingSlider label="Mood" value={mood} onChange={setMood} />

        <TouchableOpacity
          style={[styles.submitButton, loading && styles.submitButtonDisabled]}
          onPress={submitRating}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="#fff" />
          ) : (
            <Text style={styles.submitButtonText}>
              {todayRated ? 'Update Rating' : 'Submit Rating'}
            </Text>
          )}
        </TouchableOpacity>

        <View style={styles.infoBox}>
          <Ionicons name="information-circle-outline" size={20} color="#007AFF" />
          <Text style={styles.infoText}>
            Your avatar will be generated based on your daily ratings. Rate each aspect from 1-10!
          </Text>
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  avatarSection: {
    backgroundColor: '#fff',
    padding: 24,
    alignItems: 'center',
    borderBottomWidth: 1,
    borderBottomColor: '#e0e0e0',
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 16,
  },
  avatarContainer: {
    width: 200,
    height: 200,
    borderRadius: 100,
    backgroundColor: '#f5f5f5',
    justifyContent: 'center',
    alignItems: 'center',
    overflow: 'hidden',
  },
  avatar: {
    width: '100%',
    height: '100%',
  },
  avatarPlaceholder: {
    justifyContent: 'center',
    alignItems: 'center',
  },
  placeholderText: {
    marginTop: 8,
    fontSize: 12,
    color: '#8E8E93',
    textAlign: 'center',
  },
  ratingSection: {
    padding: 24,
  },
  sectionTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 4,
  },
  sectionSubtitle: {
    fontSize: 14,
    color: '#666',
    marginBottom: 24,
  },
  sliderContainer: {
    marginBottom: 24,
  },
  sliderHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  sliderLabel: {
    fontSize: 16,
    fontWeight: '600',
    color: '#333',
  },
  valueContainer: {
    flexDirection: 'row',
    alignItems: 'baseline',
  },
  valueText: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#007AFF',
  },
  valueMax: {
    fontSize: 14,
    color: '#8E8E93',
    marginLeft: 2,
  },
  dotsContainer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  dot: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#e0e0e0',
    justifyContent: 'center',
    alignItems: 'center',
  },
  dotActive: {
    backgroundColor: '#007AFF',
  },
  dotText: {
    fontSize: 12,
    color: '#8E8E93',
    fontWeight: '600',
  },
  dotTextActive: {
    color: '#fff',
  },
  submitButton: {
    backgroundColor: '#34C759',
    borderRadius: 12,
    padding: 16,
    alignItems: 'center',
    marginTop: 8,
  },
  submitButtonDisabled: {
    opacity: 0.6,
  },
  submitButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  infoBox: {
    flexDirection: 'row',
    backgroundColor: '#E8F4FF',
    padding: 16,
    borderRadius: 12,
    marginTop: 24,
    gap: 12,
  },
  infoText: {
    flex: 1,
    fontSize: 14,
    color: '#007AFF',
    lineHeight: 20,
  },
});
